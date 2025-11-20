import requests
from typing import Any, Type, Optional
from pydantic import BaseModel, Field
from crewai.tools import BaseTool
import os

class GitHubRepoScannerSchema(BaseModel):
    '''Input schema for GitHubRepoScanner.'''
    repo: str = Field(..., description="The name of the repository in format 'owner/repo'. Required")
    branch: str = Field(..., description="The branch name in the repository. Required")
    path: Optional[str] = Field("", description="Optional path within the repository to scan. Default is root.")

class GitHubRepoScanner(BaseTool):
    '''
    GitHubRepoScanner - A tool to scan through any repository in GitHub.
    '''

    name: str = "GitHub Repo Scanner"
    description: str = "Tool to scan through any repository in GitHub to list files and directories."
    args_schema: Type[BaseModel] = GitHubRepoScannerSchema

    def construct_url(self, repo: str, branch: str, path: Optional[str]) -> str:
        path = path or ""
        base_url = f"https://api.github.com/repos/{repo}/contents/{path}"
        url = f"{base_url}?ref={branch}"
        return url

    def _run(self, repo: str, branch: str, path: Optional[str] = "") -> str:
        github_token = os.environ.get("GITHUB_TOKEN")
        
        try:
            print(f"Scanning GitHub repository: {repo} on branch {branch} with path {path}")
            url = self.construct_url(repo, branch, path)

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
            
            # Format the response to show file/directory structure
            if isinstance(data, list):
                items = []
                for item in data:
                    item_type = item.get("type", "unknown")
                    item_name = item.get("name", "unknown")
                    item_path = item.get("path", "unknown")
                    items.append(f"- {item_name} ({item_type}) - path: {item_path}")
                
                result = f"Scan successful. Found {len(items)} items:\n" + "\n".join(items)
            else:
                result = f"Scan successful. Response: {data}"

            return result

        except requests.RequestException as e:
            return f"Error scanning repository: {str(e)}"
