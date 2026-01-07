# Graph-Based RAG Knowledge Base

A sophisticated knowledge representation system for codebase analysis that builds a knowledge graph from repository scanning, enabling advanced querying and retrieval for AI-powered development workflows.

## Overview

The Graph RAG Knowledge Base creates a structured representation of your codebase by:

1. **Parsing source files** to extract code entities (classes, functions, methods, imports)
2. **Building relationships** between entities (inheritance, imports, calls, definitions)
3. **Indexing by file and type** for efficient retrieval
4. **Converting to knowledge sources** for CrewAI integration

## Features

### 🔍 Code Entity Extraction
- **Python**: Classes, functions, methods, imports, decorators, docstrings
- **JavaScript/TypeScript**: Classes, functions, arrow functions, imports, inheritance
- **Metadata**: Signatures, line numbers, parent relationships

### 🕸️ Relationship Mapping
- **Imports**: Track module dependencies
- **Inheritance**: Class hierarchies
- **Definitions**: Method-class relationships
- **Calls**: Function invocations (future)

### 📊 Query Capabilities
- Search entities by name and type
- Get all entities in a file
- Find dependencies and dependents
- Filter by entity type (class, function, method, import)

### 💾 Persistence
- Save/load knowledge graphs as JSON
- Incremental updates
- Version control friendly

## Usage

### Basic Usage

```python
from productdevteam.knowledge import GraphRAGKnowledgeBase

# Initialize
kb = GraphRAGKnowledgeBase(base_directory="./knowledge/graph_rag")

# Add repository info
kb.add_repository_info(owner="myorg", repo="myrepo", branch="main")

# Parse and add files
python_code = '''
class MyClass:
    def my_method(self):
        pass
'''
kb.add_file("src/myfile.py", python_code)

# Save
kb.save()
```

### Integration with ProductDevTeam Crew

```python
from productdevteam.crew import ProductDevTeam

# Initialize crew
crew = ProductDevTeam(output_directory="./output")

# Build KB from GitHub repository
crew.build_graph_rag_kb_from_repo(
    owner="your-org",
    repo="your-repo",
    branch="main",
    file_extensions=['.py', '.js', '.ts']
)

# The KB is now available as a knowledge source for all agents
# Use in solution_builder_crew() or other crews

# Or load existing KB
crew.load_graph_rag_kb("graph_rag_kb.json")
```

### Querying the Knowledge Base

```python
# Search for entities
results = kb.search_entities("DataProcessor")
for entity in results:
    print(f"{entity.name} ({entity.type}) in {entity.file_path}:{entity.line_number}")

# Get all classes
classes = kb.get_entities_by_type("class")

# Get entities in a specific file
entities = kb.get_file_entities("src/processor.py")

# Get file dependencies
deps = kb.get_dependencies("src/processor.py")
dependents = kb.get_dependents("src/processor.py")

# Convert to CrewAI knowledge source
knowledge_source = kb.to_knowledge_source()
```

## Data Model

### CodeEntity
Represents a code entity:
```python
@dataclass
class CodeEntity:
    name: str              # Entity name
    type: str              # 'function', 'class', 'method', 'import'
    file_path: str         # File path
    line_number: int       # Line number
    docstring: Optional[str]
    signature: Optional[str]
    parent: Optional[str]  # Parent class/module
    metadata: Dict[str, Any]
```

### CodeRelationship
Represents a relationship between entities:
```python
@dataclass
class CodeRelationship:
    source: str            # Source entity name
    target: str            # Target entity name
    relationship_type: str # 'imports', 'calls', 'inherits', 'defines'
    source_file: str
    target_file: Optional[str]
    metadata: Dict[str, Any]
```

## Architecture

```
GraphRAGKnowledgeBase
├── entities: Dict[str, CodeEntity]
│   └── Indexed by: entity_id = "file:name:line"
├── relationships: List[CodeRelationship]
├── file_index: Dict[str, List[str]]
│   └── file_path -> entity_ids
├── type_index: Dict[str, List[str]]
│   └── entity_type -> entity_ids
└── repository_info: Dict[str, Any]
```

## Language Support

### Python
- ✅ Classes and inheritance
- ✅ Functions and methods
- ✅ Imports (import, from...import)
- ✅ Decorators
- ✅ Docstrings
- ✅ Type hints (in signatures)
- ✅ Async functions

### JavaScript/TypeScript
- ✅ Classes and extends
- ✅ Functions (function declarations)
- ✅ Arrow functions (const/let/var)
- ✅ Imports (ES6 modules)
- ⚠️  Limited: Exports, JSX components

### Future Support
- 🔄 Java
- 🔄 Go
- 🔄 Rust
- 🔄 C++

## Integration with CrewAI

The Graph RAG KB seamlessly integrates with CrewAI workflows:

1. **Automatic Knowledge Source Creation**: Converts graph to `StringKnowledgeSource`
2. **Codebase Helper Task**: Use with `codebase_helper_task()` for analysis
3. **Solution Design**: Informs solution analysts with codebase structure
4. **Impact Analysis**: Understand dependencies before changes

### Example Crew Configuration

```python
@crew
def solution_builder_crew(self) -> Crew:
    # Build or load Graph RAG KB
    self.build_graph_rag_kb_from_repo(
        owner="myorg",
        repo="myrepo"
    )
    
    return Crew(
        agents=[self.solution_analyst()],
        tasks=[self.solution_analyst_task()],
        knowledge_sources=self.knowledge_sources,  # Includes graph RAG KB
        process=Process.hierarchical,
        manager_agent=self.delivery_manager()
    )
```

## Storage Format

Knowledge bases are stored as JSON:

```json
{
  "repository_info": {
    "owner": "myorg",
    "repo": "myrepo",
    "branch": "main",
    "full_name": "myorg/myrepo"
  },
  "entities": {
    "src/file.py:ClassName:10": {
      "name": "ClassName",
      "type": "class",
      "file_path": "src/file.py",
      "line_number": 10,
      "docstring": "Class documentation",
      "metadata": {...}
    }
  },
  "relationships": [
    {
      "source": "src/file.py",
      "target": "os",
      "relationship_type": "imports",
      "source_file": "src/file.py"
    }
  ]
}
```

## Performance Considerations

- **Memory**: Entities stored in-memory; suitable for codebases up to ~10K files
- **Parsing**: AST parsing for Python; regex for JS/TS
- **Storage**: JSON format; consider compression for large codebases
- **Indexing**: O(1) lookups by file/type

## Best Practices

1. **Incremental Updates**: Build KB once, load for subsequent runs
2. **File Filtering**: Limit to relevant file extensions
3. **Branch Management**: Use feature branches for experimental analysis
4. **Periodic Refresh**: Rebuild KB when codebase changes significantly
5. **Validation**: Check entity counts after building

## Troubleshooting

### KB Not Building
- Check GitHub access tokens
- Verify repository permissions
- Confirm file extensions match

### Missing Entities
- Syntax errors in source files are logged but skipped
- Check language detection
- Review parsed file output

### Large Memory Usage
- Filter to specific file extensions
- Process in batches
- Consider subgraph extraction

## Examples

See `examples/graph_rag_usage.py` for comprehensive examples including:
- Building KB from repository
- Querying entities and relationships
- CrewAI integration
- Advanced usage patterns

## Future Enhancements

- 🔄 Call graph analysis
- 🔄 Data flow tracking
- 🔄 Test coverage mapping
- 🔄 Change impact prediction
- 🔄 Code smell detection
- 🔄 Vector embeddings for semantic search
- 🔄 GraphQL API for querying
