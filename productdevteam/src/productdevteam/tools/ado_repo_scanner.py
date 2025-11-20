import requests
from typing import Any, Type, Optional
from pydantic import BaseModel, Field
from crewai.tools import BaseTool
import base64
import os

class ADORepoScannerSchema(BaseModel):
    '''Input schema for ADORepoScanner.'''
    repo: str = Field(..., description="The name of the repository to scan. Required")
    branch: str = Field(..., description="The branch name in the repository. Required")
    path: Optional[str] = Field(None, description="Optional path within the repository to scan.")
    recursion: str = Field("oneLevel", description="Recursion level for scanning. Options: [oneLevel (default), oneLevelPlusNestedEmptyFolders, full]. DO NOT USE 'full' recursion on the root path as it may lead to very large responses.")

class ADORepoScanner(BaseTool):
    '''
    ADORepoScanner - A tool to scan through any repository in Azure DevOps (ADO).
    '''

    name: str = "ADO Repo Scanner"
    description: str = "Tool to scan through any repository in Azure DevOps (ADO) one level at a time."
    args_schema: Type[BaseModel] = ADORepoScannerSchema
    api_version: str = "7.1"

    def construct_url(self, org: str, project: str, repo: str, branch: str, path: Optional[str], recursion: str) -> str:
        if recursion == "full" and not path:
            raise ValueError("Recursion level 'full' requires a path to be specified.")

        base_url = f"https://dev.azure.com/{org}/{project}/_apis/git/repositories/{repo}/items?api-version={self.api_version}"
        url = f"{base_url}&scopePath={path or ''}&recursionLevel={recursion}&versionDescriptor.version={branch}&versionDescriptor.versionType=branch"
        return url

    def _run(self, repo: str, branch: str, path: Optional[str] = None, recursion: str = "oneLevel") -> str:
        org = os.environ.get("ADO_ORG")
        project = os.environ.get("ADO_PROJECT")
        pat = os.environ.get("ADO_PAT")
        try:
            print(f"Scanning repository: {org}/{project}/{repo} on branch {branch} with recursion level {recursion} and path {path}")
            url = self.construct_url(org, project, repo, branch, path, recursion)

            auth_token = base64.b64encode(f":{pat}".encode()).decode()
            headers = {
                "Authorization": f"Basic {auth_token}",
                "Content-Type": "application/json"
            }

            response = requests.get(url, headers=headers)
            response.raise_for_status()

            return f"Scan successful. Response: {response.json()}"

        except requests.RequestException as e:
            return f"Error scanning repository: {str(e)}"