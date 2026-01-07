from crewai import Agent, Crew, Process, Task
from crewai.project import CrewBase, agent, crew, task
from crewai.agents.agent_builder.base_agent import BaseAgent
from crewai.knowledge.source.string_knowledge_source import StringKnowledgeSource
from crewai_tools import CodeInterpreterTool, FileReadTool, GithubSearchTool
from crewai import LLM

from typing import List, Optional
from .tools import (
    GitHubFileReader, 
    GitHubRepoScanner, 
    GitHubFileReader, 
    GitHubRepoScanner,
    FileUpdaterTool,
    FileWriterTool,
    GraphRAGSearchTool,
    GraphRAGDependencyTool,
    GraphRAGChangesTool
)
from .knowledge import GraphRAGKnowledgeBase

import boto3
import os
import re
import json
import requests
from pydantic import BaseModel, Field
import datetime

# Create boto3 session
session = boto3.Session()

class Models:
    OPUS_4_1_20250805_V1 = "bedrock/us.anthropic.claude-opus-4-1-20250805-v1:0"
    HAIKU_3_5_20241022_V1 = "bedrock/us.anthropic.claude-3-5-haiku-20241022-v1:0"

manager_llm = LLM(
    model=Models.OPUS_4_1_20250805_V1
)

class CodeReviewFeedback(BaseModel):
    code_being_reviewed: str = Field(description="The snippet of code being reviewed")
    review_comments_markdown: str = Field(description="Review comments in markdown format")
    review_timestamp: datetime.datetime = Field(description="Timestamp when review was performed")
    passed_review: bool = Field(description="Does the code pass your review or not?")

@CrewBase
class ProductDevTeam():
    """Productdevteam crew"""

    agents: List[BaseAgent]
    tasks: List[Task]
    output_directory: str = "./output"

    file_reader = FileReadTool()
    code_interpreter = CodeInterpreterTool()

    file_updater_tool = FileUpdaterTool()
    knowledge_sources = []
    logs = []

    graph_rag_kb: Optional[GraphRAGKnowledgeBase] = None
    github_rag_tool: Optional[GithubSearchTool] = None
    graph_rag_search_tool: Optional[GraphRAGSearchTool] = None
    graph_rag_dependency_tool: Optional[GraphRAGDependencyTool] = None
    graph_rag_changes_tool: Optional[GraphRAGChangesTool] = None
    
    def __init__(self, output_directory: str = "./output", enable_graph_rag: bool = False, **kwargs):
        """Initialize ProductDevTeam with configurable output directory and optional tools.
        
        Args:
            output_directory: Directory for outputs
            github_repo: Optional GitHub repository in format 'owner/repo' to enable GitHub search tool
            enable_graph_rag: Whether to enable GraphRAG knowledge base and tools
        """
        super().__init__(**kwargs)
        self.output_directory = output_directory
        self.file_updater_tool = FileUpdaterTool(base_directory=self.output_directory, file_names=['solution_design.md'])
        self.logs = []
        
        # Initialize GraphRAG KB and tools if enabled
        if enable_graph_rag:
            kb_dir = f"{output_directory}/graph_rag"
            os.makedirs(kb_dir, exist_ok=True)
            kb_file = f"{kb_dir}/graph_rag_kb.json"
            
            # Initialize GraphRAG KB with both file_path (for BaseFileKnowledgeSource) and base_directory (for GraphRAG)
            self.graph_rag_kb = GraphRAGKnowledgeBase(
                file_path=kb_file,
                base_directory=kb_dir
            )
            self.graph_rag_search_tool = GraphRAGSearchTool(graph_rag_kb=self.graph_rag_kb)
            self.graph_rag_dependency_tool = GraphRAGDependencyTool(graph_rag_kb=self.graph_rag_kb)
            self.graph_rag_changes_tool = GraphRAGChangesTool(graph_rag_kb=self.graph_rag_kb)

    @agent
    def solution_analyst(self) -> Agent:
        return Agent(
            config=self.agents_config['solution_analyst'],
            tools=[self.file_reader],  # GitHubFileReader(), GitHubRepoScanner(), 
            allow_delegation=True,
            max_iter=10
        )
    
    @agent
    def lead_product_engineer(self) -> Agent:
        tools = [self.file_reader, GitHubFileReader(), GitHubRepoScanner()]
        if self.github_rag_tool:
            tools.append(self.github_rag_tool)
        if self.graph_rag_search_tool:
            tools.extend([self.graph_rag_search_tool, self.graph_rag_dependency_tool])
        return Agent(
            config=self.agents_config['lead_product_engineer'],
            tools=tools,
            allow_delegation=True,
            max_iter=10
        )
    
    @agent
    def python_engineer(self) -> Agent:
        tools = [FileUpdaterTool(base_directory=os.path.join(self.output_directory, 'src')), GitHubFileReader(), GitHubRepoScanner()]
        if self.github_rag_tool:
            tools.append(self.github_rag_tool)
        if self.graph_rag_search_tool:
            tools.extend([self.graph_rag_search_tool, self.graph_rag_dependency_tool, self.graph_rag_changes_tool])
        return Agent(
            config=self.agents_config['python_engineer'],
            tools=tools,
            allow_delegation=True
        )
    
    @agent
    def delivery_manager(self) -> Agent:
        return Agent(
            config=self.agents_config['delivery_manager'],
            allow_delegation=True,
            llm=manager_llm,
            max_iter=10
            # The delivery manager orchestrates codebase_expert and solution_analyst
            # Used as manager_agent in Crews, not assigned to tasks
        )

    @task
    def document_cleanup_task(self) -> Task:
        return Task(
            config=self.tasks_config['document_cleanup_task'],
            tools=[self.file_reader, self.file_updater_tool],  # , self.file_updater_tool,
            context=[self.solution_analyst_task(), self.product_engineer_scrum_task(), self.codebase_helper_task(), self.python_logic_task()]
            # agents=[self.codebase_helper()],
        )

    @task
    def codebase_helper_task(self) -> Task:
        self.file_updater_tool.update_file_names(['codebase_analysis.md'])
        tools = [self.file_reader, GitHubFileReader(), GitHubRepoScanner(), self.file_updater_tool]
        if self.github_rag_tool:
            tools.append(self.github_rag_tool)
        return Task(
            config=self.tasks_config['codebase_helper_task'],
            tools=tools,
            # agents=[self.codebase_helper()],
        )

    @task
    def solution_analyst_task(self) -> Task:
        self.file_updater_tool.update_file_names(['solution_design.md'])
        return Task(
            config=self.tasks_config['solution_analyst_task'],
            agents=[self.solution_analyst()],
            tools=[
                # FileWriterTool(base_directory=self.output_directory),
                self.file_updater_tool
            ],  # GitHubFileReader(), GitHubRepoScanner(), 
            # human_input=True
        )

    @task
    def product_engineer_scrum_task(self) -> Task:
        self.file_updater_tool.update_file_names(['scrum_plan.md'])
        return Task(
            config=self.tasks_config['product_engineer_scrum_task'],
            # human_input=True,
            tools=[
                self.file_updater_tool,
                # FileUpdaterTool(base_directory=self.output_directory, file_names=['scrum_plan.md'])
            ],  # GitHubFileReader(), GitHubRepoScanner(), 
        )
    
    @task
    def python_logic_task(self) -> Task:
        tools = [FileUpdaterTool(base_directory=os.path.join(self.output_directory, 'src')), self.file_reader, GitHubFileReader(), GitHubRepoScanner()]
        if self.github_rag_tool:
            tools.append(self.github_rag_tool)
        if self.graph_rag_search_tool:
            tools.extend([self.graph_rag_search_tool, self.graph_rag_dependency_tool])
        return Task(
            config=self.tasks_config['python_logic_task'],
            tools=tools,
        )
    
    def load_knowledge_source(self, path: str) -> Optional[StringKnowledgeSource]:
        """
        Load the string knowledge source for solution design.
        """
        content = ""
        try: 
            with open(path, "r") as f:
                content = f.read()
            
            kb = StringKnowledgeSource(content=content)
            return kb
        except FileNotFoundError:
            print(f"Warning: Knowledge source file not found at {path}. Proceeding without it.")
            return None
    
    def fetch_latest_commit_id(self, owner: str, repo: str, branch: str = "main") -> Optional[str]:
        """
        Fetch the latest commit ID for a repository branch from GitHub.
        
        Args:
            owner: Repository owner
            repo: Repository name
            branch: Branch name
            
        Returns:
            Latest commit SHA/ID or None if failed
        """
        
        github_token = os.environ.get("GITHUB_TOKEN")
        
        try:
            url = f"https://api.github.com/repos/{owner}/{repo}/commits/{branch}"
            headers = {
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": "2022-11-28"
            }
            
            if github_token:
                headers["Authorization"] = f"Bearer {github_token}"
            
            response = requests.get(url, headers=headers)
            response.raise_for_status()
            
            data = response.json()
            commit_sha = data.get('sha')
            
            if commit_sha:
                print(f"✅ Fetched latest commit ID: {commit_sha[:8]}... (full: {commit_sha})")
                return commit_sha
            else:
                print(f"⚠️  No commit SHA found in response")
                return None
                
        except Exception as e:
            print(f"⚠️  Error fetching commit ID: {e}")
            return None
    
    def build_graph_rag_kb_from_repo(
        self, 
        owner: str, 
        repo: str, 
        branch: str = "main",
        commit_id: Optional[str] = None,
        file_extensions: List[str] = ['.py', '.js', '.ts', '.jsx', '.tsx']
    ) -> GraphRAGKnowledgeBase:
        """
        Build graph RAG knowledge base by scanning a GitHub repository.
        
        Args:
            owner: Repository owner
            repo: Repository name
            branch: Branch name
            commit_id: Optional commit ID/hash to track (will fetch latest if not provided)
            file_extensions: File extensions to process
            
        Returns:
            Populated GraphRAGKnowledgeBase
        """
        if self.graph_rag_kb is None:
            kb_dir = f"{self.output_directory}/graph_rag"
            os.makedirs(kb_dir, exist_ok=True)
            kb_file = f"{kb_dir}/graph_rag_kb.json"
            self.graph_rag_kb = GraphRAGKnowledgeBase(
                file_path=kb_file,
                base_directory=kb_dir
            )
        
        # Fetch commit ID if not provided
        if commit_id is None:
            commit_id = self.fetch_latest_commit_id(owner, repo, branch)
        
        # Set repository info with commit ID
        self.graph_rag_kb.add_repository_info(owner, repo, branch, commit_id)
        
        # Scan repository structure
        scanner = GitHubRepoScanner()
        reader = GitHubFileReader()
        
        commit_info = f" @ {commit_id[:8]}" if commit_id else ""
        print(f"🔍 Scanning repository {owner}/{repo}{commit_info} for graph RAG KB...")
        
        try:
            # Get repository structure
            repo_structure = scanner._run(f"{owner}/{repo}", branch=branch)
            
            # Parse structure to find relevant files
            files_to_process = []
            for line in repo_structure.split('\n'):
                for ext in file_extensions:
                    if ext in line:
                        # Extract file path from structure
                        match = re.search(r'([a-zA-Z0-9_/.-]+' + re.escape(ext) + ')', line)
                        if match:
                            files_to_process.append(match.group(1))
                        break
            
            print(f"   Found {len(files_to_process)} files to process")
            
            # Process each file
            for file_path in files_to_process:
                try:
                    print(f"   Processing: {file_path}")
                    content = reader._run(
                        f"{owner}/{repo}",
                        branch=branch,
                        file_path=file_path
                    )
                    
                    if content and not content.startswith("Error"):
                        self.graph_rag_kb.add_file(file_path, content, commit_id=commit_id)
                except Exception as e:
                    print(f"   ⚠️  Error processing {file_path}: {e}")
            
            # Create reference point with commit ID
            if commit_id:
                self.graph_rag_kb.create_reference_point(f"commit_{commit_id[:8]}", commit_id)
            
            # Save the knowledge base
            self.graph_rag_kb.save()
            
            # Convert to knowledge source and add to crew
            kb_source = self.graph_rag_kb.to_knowledge_source()
            self.knowledge_sources.append(kb_source)
            
            print(f"✅ Graph RAG KB built successfully!")
            print(f"   Entities: {len(self.graph_rag_kb.entities)}")
            print(f"   Relationships: {len(self.graph_rag_kb.relationships)}")
            
            return self.graph_rag_kb
        except Exception as e:
            print(f"❌ Error building graph RAG KB: {e}")
            return self.graph_rag_kb
    
    def load_graph_rag_kb(self, filename: str = "graph_rag_kb.json") -> bool:
        """
        Load a previously saved graph RAG knowledge base.
        
        Args:
            filename: Filename to load from
            
        Returns:
            True if loaded successfully
        """
        try:
            if self.graph_rag_kb is None:
                kb_dir = f"{self.output_directory}/graph_rag"
                kb_file = f"{kb_dir}/graph_rag_kb.json"
                self.graph_rag_kb = GraphRAGKnowledgeBase(
                    file_path=kb_file,
                    base_directory=kb_dir
                )
            
            self.graph_rag_kb.load(filename)
            
            # Add to knowledge sources
            kb_source = self.graph_rag_kb.to_knowledge_source()
            if kb_source not in self.knowledge_sources:
                self.knowledge_sources.append(kb_source)
            
            return True
        except Exception as e:
            print(f"❌ Error loading graph RAG KB: {e}")
            return False

    @crew
    def solution_builder_crew(self) -> Crew:
        """Creates the Productdevteam crew"""
        
        self.knowledge_sources.append(self.load_knowledge_source(f"{self.output_directory}/codebase_summary.md"))
        self.file_updater_tool.update_kbs(self.knowledge_sources)
        self.file_updater.update_file_names(['solution_design.md'])

        return Crew(
            # agents=self.agents,
            agents=[
                self.solution_analyst(),
                # self.lead_product_engineer(),
                # self.python_engineer()
            ],
            # tasks=self.tasks,
            tasks=[
                self.solution_analyst_task(),
                # self.product_engineer_scrum_task(),
                self.codebase_helper_task(),
                self.document_cleanup_task()
                # self.python_logic_task(), 
                # self.file_writer_task()
            ],
            process=Process.hierarchical,
            verbose=True,
            max_iter=10,
            manager_agent=self.delivery_manager(),
            knowledge_sources=self.knowledge_sources,
            reasoning=True,
            embedder={
                "provider": "amazon-bedrock",
                "config": {
                    "model_name": "amazon.titan-embed-text-v2:0",
                    "session": session
                }
            },
        )

    @crew
    def scrum_crew(self) -> Crew:
        """Creates the Scrum Builder Engineer crew"""

        # self.file_updater_tool = FileUpdaterTool(base_directory=self.output_directory, file_names=['scrum_plan.md'])

        self.knowledge_sources.append(self.load_knowledge_source(f"{self.output_directory}/solution_design.md"))
        self.knowledge_sources.append(self.load_knowledge_source(f"{self.output_directory}/codebase_analysis.md"))
        self.file_updater_tool.update_kbs(self.knowledge_sources)
        
        return Crew(
            agents=[self.lead_product_engineer()],
            tasks=[
                self.product_engineer_scrum_task(), 
                self.codebase_helper_task(),
                self.document_cleanup_task(),
                # self.file_writer_task()
            ],
            process=Process.hierarchical,
            verbose=True,
            max_iter=10,
            manager_agent=self.delivery_manager(),
            knowledge_sources=self.knowledge_sources,
            output_log_file=f"{self.output_directory}/scrum_builder_crew_log.json",
            reasoning=True,
            embedder={
                "provider": "amazon-bedrock",
                "config": {
                    "model_name": "amazon.titan-embed-text-v2:0",
                    "session": session
                }
            },
        )

    def step_log_fn(self, x) -> str:
        try:
            self.logs.append({ "action_type": type(x).__name__, **x.__dict__, "result": json.loads(x.result) if type(x.result) == str else x.result })
        except:
            if hasattr(x,'result'):
                self.logs.append({ "action_type": type(x).__name__, **x.__dict__, "result": str(x.result) })
            else:
                self.logs.append({ "action_type": type(x).__name__, **x.__dict__ })
        # print("Logging step", self.logs[-1])

        with open(f"{self.output_directory}/crew_step_logs.json", "w") as f:
            json.dump(self.logs, f, indent=2)

    def task_log_fn(self, x) -> str:
        self.logs.append(x)

    @crew
    def python_crew(self) -> Crew:
        """Creates the Python Engineer crew"""

        # Load knowledge sources
        # self.knowledge_sources.append(self.load_knowledge_source(f"{self.output_directory}/solution_design.md"))
        # self.knowledge_sources.append(self.load_knowledge_source(f"{self.output_directory}/codebase_analysis.md"))
        # self.knowledge_sources.append(self.load_knowledge_source(f"{self.output_directory}/scrum_plan.md"))

        # Initialize or load GraphRAG KB if enabled
        if self.graph_rag_kb:
            if os.path.exists(os.path.join(self.output_directory, "graph_rag/graph_rag_kb.json")) is False:
                print(f'No existing KB found. Building new graph RAG KB...')
                self.build_graph_rag_kb_from_repo(owner="shivomthakkar", repo="crew_ui", branch="main")
            else:
                print(f'Loading existing KB from {os.path.join(self.output_directory, "graph_rag/graph_rag_kb.json")}')
                self.load_graph_rag_kb("graph_rag_kb.json")

                current_commit_id = self.fetch_latest_commit_id(owner="shivomthakkar", repo="crew_ui", branch="main")
                if current_commit_id != self.graph_rag_kb.repository_info.get("commit_id", None):
                    print(f"🔄 Detected new commit ID. Rebuilding graph RAG KB...")
                    self.build_graph_rag_kb_from_repo(owner="shivomthakkar", repo="crew_ui", branch="main")
                else:
                    print(f"✅ Graph RAG KB is up-to-date with commit ID {current_commit_id[:8]}")
        
        # Add GraphRAGKnowledgeBase if available
        kb_sources = self.knowledge_sources.copy()
        if self.graph_rag_kb and len(self.graph_rag_kb.entities) > 0:
            graph_kb_source = self.graph_rag_kb.to_knowledge_source()
            kb_sources.append(graph_kb_source)
            print(f"📚 Added GraphRAG KB with {len(self.graph_rag_kb.entities)} entities to python_crew")
        
        return Crew(
            agents=[self.python_engineer()],
            tasks=[
                self.python_logic_task(), 
                # self.file_writer_task()
            ],
            process=Process.sequential,
            verbose=True,
            stream=True,
            # manager_agent=self.delivery_manager(),
            knowledge_sources=kb_sources,
            step_callback=self.step_log_fn,
            task_callback=self.task_log_fn,
            output_log_file=f"{self.output_directory}/python_crew_log.json",
            planning=True,
            planning_llm=manager_llm,
            reasoning=True,
            embedder={
                "provider": "amazon-bedrock",
                "config": {
                    "model_name": "amazon.titan-embed-text-v2:0",
                    "session": session
                }
            },
        )
