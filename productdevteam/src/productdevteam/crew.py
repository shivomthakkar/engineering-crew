from crewai import Agent, Crew, Process, Task
from crewai.project import CrewBase, agent, crew, task
from crewai.agents.agent_builder.base_agent import BaseAgent
from crewai_tools import CodeInterpreterTool, FileWriterTool
from typing import List
from .tools import ADOFileReader, ADORepoScanner, GitHubFileReader, GitHubRepoScanner
import boto3
from crewai.memory import LongTermMemory, ShortTermMemory, EntityMemory
from crewai.memory.storage.rag_storage import RAGStorage
from crewai.memory.storage.ltm_sqlite_storage import LTMSQLiteStorage

# Create boto3 session
session = boto3.Session()


@CrewBase
class Productdevteam():
    """Productdevteam crew"""

    agents: List[BaseAgent]
    tasks: List[Task]

    # file_writer = FileWriterTool(directory='./output/')
    code_interpreter = CodeInterpreterTool()

    def delivery_lead(self) -> Agent:
        return Agent(
            role="Delivery Lead with expertise in project management, team coordination, and ensuring timely delivery of software projects.",
            goal="Ensure that the project is delivered on time, within scope, and meets quality standards by coordinating between different teams and managing resources effectively.",
            backstory="""
                As a Delivery Lead with over 10 years of experience in managing software projects, you play a crucial role in ensuring that all aspects of the project are aligned with the business objectives. 
                You are adept at risk management, stakeholder communication, and resource allocation. Your expertise lies in coordinating between various teams, including development, QA, and operations, 
                to ensure smooth project execution. You are responsible for tracking progress, resolving issues, and ensuring that the final deliverable meets the expected quality standards.
            """,
            allow_delegation=True,
            # tools=[ADOFileReader(), ADORepoScanner()],
            # reasoning=True,
            # verbose=True
        )
    
    @agent
    def solution_analyst(self) -> Agent:
        return Agent(
            config=self.agents_config['solution_analyst'],
            tools=[ADOFileReader(), ADORepoScanner()],
            max_iter=3,
            # allow_delegation=True
            # reasoning=True,
            # verbose=True
        )
    
    @agent
    def lead_product_engineer(self) -> Agent:
        return Agent(
            config=self.agents_config['lead_product_engineer'],
            tools=[ADOFileReader(), ADORepoScanner()],
            max_iter=3,
            memory=True,
        )
    
    @agent
    def react_engineer(self) -> Agent:
        return Agent(
            config=self.agents_config['react_engineer'],
            tools=[ADOFileReader(), ADORepoScanner(), FileWriterTool(directory='./output/'), self.code_interpreter],
            memory=True,
            # verbose=True
        )
    
    @agent
    def python_engineer(self) -> Agent:
        return Agent(
            config=self.agents_config['python_engineer'],
            tools=[ADOFileReader(), ADORepoScanner(), FileWriterTool(directory='./output/'), self.code_interpreter],
            memory=True,
            # verbose=True
        )
    
    @task
    def solution_analyst_task(self) -> Task:
        return Task(
            config=self.tasks_config['solution_analyst_task'],
            tools=[ADOFileReader(), ADORepoScanner()],
        )
    
    @task
    def lead_product_engineer_task(self) -> Task:
        return Task(
            config=self.tasks_config['lead_product_engineer_task'],
            tools=[ADOFileReader(), ADORepoScanner()],
        )
    
    @task
    def codebase_summarizer_task(self) -> Task:
        return Task(
            config=self.tasks_config['codebase_summarizer_task'],
            tools=[ADOFileReader(), ADORepoScanner(), FileWriterTool(directory='./output/')],
            agents=[self.lead_product_engineer()],
        )
    
    # @task
    # def functional_react_task(self) -> Task:
    #     return Task(
    #         config=self.tasks_config['functional_react_task'],
    #     )
    
    # @task
    # def repo_analyzer_task(self) -> Task:
    #     return Task(
    #         config=self.tasks_config['repo_analyzer_task'],
    #         agents=[self.solution_analyst(), self.lead_product_engineer(), self.react_engineer()]
    #     )
    
    @task
    def react_logic_task(self) -> Task:
        return Task(
            config=self.tasks_config['react_logic_task'],
        )
    
    @task
    def python_logic_task(self) -> Task:
        return Task(
            config=self.tasks_config['python_logic_task'],
        )

    @crew
    def crew(self) -> Crew:
        """Creates the Productdevteam crew"""
        
        return Crew(
            agents=self.agents,
            tasks=self.tasks,
            verbose=True,
            memory=True,
            # Long-term memory for persistent storage across sessions
            long_term_memory = LongTermMemory(
                storage=LTMSQLiteStorage(
                    db_path="./memory/long_term_memory_storage.db"
                )
            ),
            # Short-term memory for current context using RAG
            short_term_memory = ShortTermMemory(
                storage = RAGStorage(
                    embedder_config={
                        "provider": "amazon-bedrock",
                        "config": {
                            "model_name": "amazon.titan-embed-text-v2:0",
                            "session": session
                        }
                    },
                    type="short_term",
                    path="./memory/"
                )
            ),
            entity_memory = EntityMemory(
                storage=RAGStorage(
                    embedder_config={
                        "provider": "amazon-bedrock",
                        "config": {
                            "model_name": "amazon.titan-embed-text-v2:0",
                            "session": session
                        }
                    },
                    type="short_term",
                    path="./memory/"
                )
            ),
            tracing=True,
            planning_llm="bedrock/us.anthropic.claude-opus-4-1-20250805-v1:0",
            # manager_agent=self.delivery_lead(),
            process=Process.sequential,
            planning=True
        )
