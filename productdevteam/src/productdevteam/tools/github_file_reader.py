import requests
from typing import Any, Type
from pydantic import BaseModel, Field
from crewai.tools import BaseTool
import base64
import os


class GitHubFileReaderSchema(BaseModel):
    '''Input schema for GitHubFileReader.'''
    repository: str = Field(..., description="Repository name in format 'owner/repo'. Required")
    branch: str = Field(..., description="Branch name in the repository. Required")
    file_path: str = Field(..., description="Path of the file to be read in the repository. Note: Do not make up file paths.")


class GitHubFileReader(BaseTool):
    '''
    GitHubFileReader - A tool to read a file from a GitHub repository. ONLY USE LEGIT FILE PATHS THAT EXIST IN THE REPO. DO NOT MAKE UP FILE PATHS.
    '''

    name: str = "GitHub File Reader"
    description: str = "A tool to read a file from a GitHub repository."
    args_schema: Type[BaseModel] = GitHubFileReaderSchema

    def _run(self, repository: str, branch: str, file_path: str) -> str:
        try:
            github_token = os.environ.get("GITHUB_TOKEN")
            print(f"Reading file from GitHub repo: {repository}/{branch}/{file_path}")

            url = f"https://api.github.com/repos/{repository}/contents/{file_path}?ref={branch}"

            headers = {
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": "2022-11-28"
            }
            
            # Add token if available
            if github_token:
                headers["Authorization"] = f"Bearer {github_token}"

            response = requests.get(url, headers=headers)
            response.raise_for_status()

            data = response.json()
            
            # GitHub API returns file content as base64 encoded
            if "content" in data:
                content = base64.b64decode(data["content"]).decode("utf-8")
                return f"File content:\n{content}"
            else:
                return f"Error: File content not found in response: {data}"

        except requests.RequestException as e:
            return f"Error reading file: {str(e)}"
        except Exception as e:
            return f"Error decoding file content: {str(e)}"
