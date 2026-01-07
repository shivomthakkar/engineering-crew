import requests
from typing import Any, Type, Optional
from pydantic import BaseModel, Field
from crewai.tools import BaseTool
import base64
import os
import json


class ADOWriterSchema(BaseModel):
    '''Input schema for ADOWriter.'''
    repository: str = Field(..., description="Repository name in Azure DevOps. Required")
    source_branch: str = Field(..., description="Source branch to create the new branch from (e.g., 'main', 'develop'). Required")
    new_branch: str = Field(..., description="Name of the new branch to create (e.g., 'feature/new-feature'). Required")
    file_path: str = Field(..., description="Path of the file to create or update in the repository (e.g., 'src/components/MyComponent.tsx'). Required")
    file_content: str = Field(..., description="Content of the file to write. Required")
    commit_message: str = Field(..., description="Commit message describing the changes. Required")


class ADOWriter(BaseTool):
    '''
    ADOWriter - A tool to create a new branch and push code changes to Azure DevOps repository.
    This tool will:
    1. Get the latest commit from the source branch
    2. Create a new branch from that commit
    3. Push the file changes to the new branch
    '''

    name: str = "ADO Writer"
    description: str = "A tool to create a new branch and push code changes to an Azure DevOps repository."
    args_schema: Type[BaseModel] = ADOWriterSchema
    api_version: str = "7.1"

    def get_latest_commit(self, org: str, project: str, repo: str, branch: str, headers: dict) -> Optional[str]:
        """Get the latest commit ID from the source branch."""
        try:
            url = f"https://dev.azure.com/{org}/{project}/_apis/git/repositories/{repo}/refs?filter=heads/{branch}&api-version={self.api_version}"
            response = requests.get(url, headers=headers)
            response.raise_for_status()
            
            refs = response.json().get('value', [])
            if refs:
                return refs[0]['objectId']
            return None
        except Exception as e:
            print(f"Error getting latest commit: {str(e)}")
            return None

    def create_branch(self, org: str, project: str, repo: str, new_branch: str, commit_id: str, headers: dict) -> bool:
        """Create a new branch from the given commit."""
        try:
            url = f"https://dev.azure.com/{org}/{project}/_apis/git/repositories/{repo}/refs?api-version={self.api_version}"
            
            payload = [{
                "name": f"refs/heads/{new_branch}",
                "oldObjectId": "0000000000000000000000000000000000000000",
                "newObjectId": commit_id
            }]
            
            response = requests.post(url, headers=headers, json=payload)
            response.raise_for_status()
            print(f"Branch '{new_branch}' created successfully")
            return True
        except requests.RequestException as e:
            # Branch might already exist
            print(f"Note: Branch creation response: {str(e)}")
            return True  # Continue anyway, branch might exist

    def push_file(self, org: str, project: str, repo: str, branch: str, file_path: str, 
                  file_content: str, commit_message: str, headers: dict) -> str:
        """Push file changes to the branch."""
        try:
            url = f"https://dev.azure.com/{org}/{project}/_apis/git/repositories/{repo}/pushes?api-version={self.api_version}"
            
            # Get the latest commit on the new branch
            latest_commit = self.get_latest_commit(org, project, repo, branch, headers)
            if not latest_commit:
                return "Error: Could not get latest commit from branch"
            
            # Prepare the push payload
            payload = {
                "refUpdates": [
                    {
                        "name": f"refs/heads/{branch}",
                        "oldObjectId": latest_commit
                    }
                ],
                "commits": [
                    {
                        "comment": commit_message,
                        "changes": [
                            {
                                "changeType": "add",  # or "edit" for existing files
                                "item": {
                                    "path": f"/{file_path}"
                                },
                                "newContent": {
                                    "content": file_content,
                                    "contentType": "rawtext"
                                }
                            }
                        ]
                    }
                ]
            }
            
            response = requests.post(url, headers=headers, json=payload)
            response.raise_for_status()
            
            result = response.json()
            return f"Successfully pushed file '{file_path}' to branch '{branch}'. Commit ID: {result.get('commits', [{}])[0].get('commitId', 'N/A')}"
            
        except requests.RequestException as e:
            return f"Error pushing file: {str(e)}"

    def _run(self, repository: str, source_branch: str, new_branch: str, 
             file_path: str, file_content: str, commit_message: str) -> str:
        try:
            organization = os.environ.get("ADO_ORG")
            project = os.environ.get("ADO_PROJECT")
            pat = os.environ.get("ADO_PAT")
            
            if not all([organization, project, pat]):
                return "Error: Missing required environment variables (ADO_ORG, ADO_PROJECT, ADO_PAT)"
            
            print(f"Writing file to ADO repo: {organization}/{project}/{repository}")
            print(f"Creating branch '{new_branch}' from '{source_branch}'")
            print(f"File: {file_path}")
            
            auth_token = base64.b64encode(f":{pat}".encode()).decode()
            headers = {
                "Authorization": f"Basic {auth_token}",
                "Content-Type": "application/json"
            }
            
            # Step 1: Get the latest commit from source branch
            source_commit = self.get_latest_commit(organization, project, repository, source_branch, headers)
            if not source_commit:
                return f"Error: Could not find source branch '{source_branch}'"
            
            # Step 2: Create new branch
            self.create_branch(organization, project, repository, new_branch, source_commit, headers)
            
            # Step 3: Push file to new branch
            result = self.push_file(organization, project, repository, new_branch, 
                                   file_path, file_content, commit_message, headers)
            
            return result

        except Exception as e:
            return f"Error: {str(e)}"
