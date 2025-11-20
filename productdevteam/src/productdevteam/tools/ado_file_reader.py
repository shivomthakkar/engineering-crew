import requests
from typing import Any, Type
from pydantic import BaseModel, Field
from crewai.tools import BaseTool
import base64
import os


class ADOFileReaderSchema(BaseModel):
    '''Input schema for ADOFileReader.'''
    repository: str = Field(..., description="Repository name in Azure DevOps. Required")
    branch: str = Field(..., description="Branch name in the repository. Required")
    file_path: str = Field(..., description="Path of the file to be read in the repository. Note: Do not make up file paths.")


class ADOFileReader(BaseTool):
    '''
    ADOFileReader - A tool to read a file from an Azure DevOps repository. ONLY USE LEGIT FILE PATHS THAT EXIST IN THE REPO. DO NOT MAKE UP FILE PATHS.
    '''

    name: str = "ADO File Reader"
    description: str = "A tool to read a file from an Azure DevOps repository."
    args_schema: Type[BaseModel] = ADOFileReaderSchema

    def _run(self, repository: str, branch: str, file_path: str) -> str:
        try:
            organization = os.environ.get("ADO_ORG")
            project = os.environ.get("ADO_PROJECT")
            pat = os.environ.get("ADO_PAT")
            print(f"Reading file from ADO repo: {organization}/{project}/{repository}/{branch}/{file_path}")
            auth_token = base64.b64encode(f":{pat}".encode()).decode()

            url = f"https://dev.azure.com/{organization}/{project}/_apis/git/repositories/{repository}/items?path={file_path}&versionDescriptor.version={branch}&versionDescriptor.versionType=branch&api-version=7.1"

            headers = {
                "Authorization": f"Basic {auth_token}",
                "Content-Type": "application/json"
            }

            response = requests.get(url, headers=headers)
            response.raise_for_status()

            return f"File content: {response.text}"

        except requests.RequestException as e:
            return f"Error reading file: {str(e)}"