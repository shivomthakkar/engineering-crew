# Productdevteam Crew

Welcome to the Productdevteam Crew project, powered by [crewAI](https://crewai.com). This template is designed to help you set up a multi-agent AI system with ease, leveraging the powerful and flexible framework provided by crewAI. Our goal is to enable your agents to collaborate effectively on complex tasks, maximizing their collective intelligence and capabilities.

## Features

- **Multi-Agent System**: Solution analyst, product engineer, and Python engineer working together
- **Graph-Based RAG Knowledge Base**: Advanced codebase analysis with knowledge graph representation
- **Git Repository Integration**: Scan and analyze GitHub repositories
- **Intelligent File Management**: Git-style diff hunks for precise file updates
- **Hierarchical Process**: Manager-led orchestration of agent tasks
- **AWS Bedrock Integration**: Claude Opus 4 for management, configurable models for agents

## Installation

Ensure you have Python >=3.10 <3.14 installed on your system. This project uses [UV](https://docs.astral.sh/uv/) for dependency management and package handling, offering a seamless setup and execution experience.

First, if you haven't already, install uv:

```bash
pip install uv
```

Next, navigate to your project directory and install the dependencies:

(Optional) Lock the dependencies and install them by using the CLI command:
```bash
crewai install
```
### Customizing

**Add your `OPENAI_API_KEY` into the `.env` file**

- Modify `src/productdevteam/config/agents.yaml` to define your agents
- Modify `src/productdevteam/config/tasks.yaml` to define your tasks
- Modify `src/productdevteam/crew.py` to add your own logic, tools and specific args
- Modify `src/productdevteam/main.py` to add custom inputs for your agents and tasks

## Running the Project

To kickstart your crew of AI agents and begin task execution, run this from the root folder of your project:

```bash
$ crewai run
```

This command initializes the ProductDevTeam Crew, assembling the agents and assigning them tasks as defined in your configuration.

This example, unmodified, will run the create a `report.md` file with the output of a research on LLMs in the root folder.

## Understanding Your Crew

The ProductDevTeam Crew is composed of multiple AI agents, each with unique roles, goals, and tools. These agents collaborate on a series of tasks, defined in `config/tasks.yaml`, leveraging their collective skills to achieve complex objectives. The `config/agents.yaml` file outlines the capabilities and configurations of each agent in your crew.

### Graph-Based RAG Knowledge Base

The crew includes an advanced **Graph RAG Knowledge Base** that builds a knowledge graph from scanned repositories:

- **Code Entity Extraction**: Identifies classes, functions, methods, imports
- **Relationship Mapping**: Tracks imports, inheritance, method definitions
- **Intelligent Querying**: Search by name, type, file, or dependencies
- **CrewAI Integration**: Automatically converts to knowledge sources

**Quick Usage:**
```python
from productdevteam.crew import ProductDevTeam

crew = ProductDevTeam(output_directory="./output")

# Build KB from GitHub repository
crew.build_graph_rag_kb_from_repo(
    owner="your-org",
    repo="your-repo",
    branch="main"
)

# Or load existing KB
crew.load_graph_rag_kb()
```

See [docs/graph_rag_kb.md](docs/graph_rag_kb.md) for detailed documentation.

## Support

For support, questions, or feedback regarding the Productdevteam Crew or crewAI.
- Visit our [documentation](https://docs.crewai.com)
- Reach out to us through our [GitHub repository](https://github.com/joaomdmoura/crewai)
- [Join our Discord](https://discord.com/invite/X4JWnZnxPb)
- [Chat with our docs](https://chatg.pt/DWjSBZn)

Let's create wonders together with the power and simplicity of crewAI.
