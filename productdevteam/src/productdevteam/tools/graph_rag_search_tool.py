"""
GraphRAG Search Tool for CrewAI.

This tool provides active search capabilities over the GraphRAG Knowledge Base,
allowing agents to query code entities, relationships, and dependencies.
"""

from typing import Any, Type, Optional, List
from pydantic import BaseModel, Field
from crewai.tools import BaseTool
import json


class GraphRAGSearchSchema(BaseModel):
    """Input schema for GraphRAGSearchTool."""
    query: str = Field(..., description="Search query for code entities, functions, classes, or relationships")
    entity_type: Optional[str] = Field(None, description="Optional filter by entity type: 'function', 'class', 'method', 'import'")
    file_path: Optional[str] = Field(None, description="Optional filter by file path")


class GraphRAGSearchTool(BaseTool):
    """
    GraphRAGSearchTool - Search through codebase knowledge graph.
    
    Enables semantic search across code entities, relationships, and dependencies
    in the analyzed codebase.
    """
    
    name: str = "GraphRAG Code Search"
    description: str = (
        "Search through the codebase knowledge graph to find functions, classes, methods, "
        "and their relationships. Can filter by entity type and file path. "
        "Use this to understand code structure, find specific implementations, "
        "or discover dependencies between components."
    )
    args_schema: Type[BaseModel] = GraphRAGSearchSchema
    graph_rag_kb: Any = Field(default=None, description="GraphRAG Knowledge Base instance")
    
    def __init__(self, graph_rag_kb: Any, **kwargs):
        """
        Initialize the tool with a GraphRAG Knowledge Base.
        
        Args:
            graph_rag_kb: GraphRAGKnowledgeBase instance to search
        """
        super().__init__(**kwargs)
        self.graph_rag_kb = graph_rag_kb
    
    def _run(
        self, 
        query: str, 
        entity_type: Optional[str] = None,
        file_path: Optional[str] = None
    ) -> str:
        """
        Search the knowledge graph for matching entities.
        
        Args:
            query: Search query string
            entity_type: Optional entity type filter
            file_path: Optional file path filter
            
        Returns:
            Formatted search results as string
        """
        try:
            if not self.graph_rag_kb:
                return "Error: GraphRAG Knowledge Base not initialized"
            
            results = []
            
            # Search entities by name
            matching_entities = self.graph_rag_kb.search_entities(query, entity_type)
            
            # Apply file path filter if specified
            if file_path:
                matching_entities = [e for e in matching_entities if file_path in e.file_path]
            
            if not matching_entities:
                return f"No entities found matching query: '{query}'"
            
            # Format results
            results.append(f"Found {len(matching_entities)} entities matching '{query}':\n")
            
            for entity in matching_entities[:10]:  # Limit to top 10 results
                result_lines = [
                    f"\n{'='*60}",
                    f"📦 {entity.type.upper()}: {entity.name}",
                    f"📄 File: {entity.file_path}:{entity.line_number}"
                ]
                
                if entity.signature:
                    result_lines.append(f"📝 Signature: {entity.signature}")
                
                if entity.docstring:
                    doc_preview = entity.docstring.split('\n')[0][:100]
                    result_lines.append(f"📚 Documentation: {doc_preview}")
                
                if entity.parent:
                    result_lines.append(f"🏗️  Parent: {entity.parent}")
                
                # Find relationships
                related = [
                    r for r in self.graph_rag_kb.relationships 
                    if r.source == entity.name or r.target == entity.name
                ]
                
                if related:
                    result_lines.append(f"🔗 Relationships: {len(related)}")
                    for rel in related[:3]:  # Show top 3 relationships
                        result_lines.append(f"   - {rel.relationship_type}: {rel.source} → {rel.target}")
                
                results.append('\n'.join(result_lines))
            
            if len(matching_entities) > 10:
                results.append(f"\n... and {len(matching_entities) - 10} more results")
            
            # Add summary statistics
            results.append(f"\n{'='*60}")
            results.append(f"📊 Summary:")
            results.append(f"   Total matches: {len(matching_entities)}")
            
            type_counts = {}
            for entity in matching_entities:
                type_counts[entity.type] = type_counts.get(entity.type, 0) + 1
            
            for etype, count in sorted(type_counts.items()):
                results.append(f"   - {etype}: {count}")
            
            return '\n'.join(results)
            
        except Exception as e:
            return f"Error searching knowledge graph: {str(e)}"


class GraphRAGDependencySchema(BaseModel):
    """Input schema for GraphRAGDependencyTool."""
    file_path: str = Field(..., description="File path to analyze dependencies for")
    direction: str = Field(
        default="both",
        description="Dependency direction: 'imports' (what this file imports), 'imported_by' (what imports this file), or 'both'"
    )


class GraphRAGDependencyTool(BaseTool):
    """
    GraphRAGDependencyTool - Analyze file dependencies and relationships.
    
    Shows what a file imports and what imports it, useful for impact analysis.
    """
    
    name: str = "GraphRAG Dependency Analyzer"
    description: str = (
        "Analyze dependencies for a specific file in the codebase. "
        "Shows what the file imports and what other files depend on it. "
        "Use this for impact analysis when changing code."
    )
    args_schema: Type[BaseModel] = GraphRAGDependencySchema
    graph_rag_kb: Any = Field(default=None, description="GraphRAG Knowledge Base instance")
    
    def __init__(self, graph_rag_kb: Any, **kwargs):
        """
        Initialize the tool with a GraphRAG Knowledge Base.
        
        Args:
            graph_rag_kb: GraphRAGKnowledgeBase instance
        """
        super().__init__(**kwargs)
        self.graph_rag_kb = graph_rag_kb
    
    def _run(self, file_path: str, direction: str = "both") -> str:
        """
        Analyze file dependencies.
        
        Args:
            file_path: Path to the file to analyze
            direction: 'imports', 'imported_by', or 'both'
            
        Returns:
            Formatted dependency analysis
        """
        try:
            if not self.graph_rag_kb:
                return "Error: GraphRAG Knowledge Base not initialized"
            
            results = [
                f"{'='*60}",
                f"📦 Dependency Analysis: {file_path}",
                f"{'='*60}\n"
            ]
            
            # Get dependencies (what this file imports)
            if direction in ["imports", "both"]:
                dependencies = self.graph_rag_kb.get_dependencies(file_path)
                results.append(f"📥 IMPORTS ({len(dependencies)} dependencies):")
                if dependencies:
                    for dep in dependencies:
                        results.append(f"   - {dep}")
                else:
                    results.append("   (no imports)")
                results.append("")
            
            # Get dependents (what imports this file)
            if direction in ["imported_by", "both"]:
                dependents = self.graph_rag_kb.get_dependents(file_path)
                results.append(f"📤 IMPORTED BY ({len(dependents)} dependents):")
                if dependents:
                    for dep in dependents:
                        results.append(f"   - {dep}")
                else:
                    results.append("   (no dependents)")
                results.append("")
            
            # Get entities in the file
            entities = self.graph_rag_kb.get_file_entities(file_path)
            results.append(f"📄 FILE CONTENTS ({len(entities)} entities):")
            
            entity_by_type = {}
            for entity in entities:
                if entity.type not in entity_by_type:
                    entity_by_type[entity.type] = []
                entity_by_type[entity.type].append(entity)
            
            for etype, items in sorted(entity_by_type.items()):
                results.append(f"\n   {etype.upper()}S ({len(items)}):")
                for entity in items[:5]:  # Show top 5 per type
                    sig = f" - {entity.signature}" if entity.signature else ""
                    results.append(f"      • {entity.name}{sig}")
                if len(items) > 5:
                    results.append(f"      ... and {len(items) - 5} more")
            
            results.append(f"\n{'='*60}")
            
            return '\n'.join(results)
            
        except Exception as e:
            return f"Error analyzing dependencies: {str(e)}"


class GraphRAGChangesSchema(BaseModel):
    """Input schema for GraphRAGChangesTool."""
    commit_id: Optional[str] = Field(None, description="Optional commit ID to show changes for")
    n: int = Field(default=5, description="Number of recent changes to show")


class GraphRAGChangesTool(BaseTool):
    """
    GraphRAGChangesTool - View recent changes and deltas in the codebase.
    
    Shows what has changed in the codebase over time.
    """
    
    name: str = "GraphRAG Changes Viewer"
    description: str = (
        "View recent changes in the codebase including additions, updates, and deletions. "
        "Can show changes for a specific commit or the most recent changes. "
        "Use this to understand what has changed recently."
    )
    args_schema: Type[BaseModel] = GraphRAGChangesSchema
    graph_rag_kb: Any = Field(default=None, description="GraphRAG Knowledge Base instance")
    
    def __init__(self, graph_rag_kb: Any, **kwargs):
        """
        Initialize the tool with a GraphRAG Knowledge Base.
        
        Args:
            graph_rag_kb: GraphRAGKnowledgeBase instance
        """
        super().__init__(**kwargs)
        self.graph_rag_kb = graph_rag_kb
    
    def _run(self, commit_id: Optional[str] = None, n: int = 5) -> str:
        """
        View recent changes.
        
        Args:
            commit_id: Optional commit ID to filter by
            n: Number of recent changes to show
            
        Returns:
            Formatted change history
        """
        try:
            if not self.graph_rag_kb:
                return "Error: GraphRAG Knowledge Base not initialized"
            
            if commit_id:
                # Get changes for specific commit
                deltas = self.graph_rag_kb.get_deltas(commit_id=commit_id)
                summary = self.graph_rag_kb.get_change_summary(commit_id)
                
                results = [
                    f"{'='*60}",
                    f"📊 Changes for commit: {commit_id[:8]}",
                    f"{'='*60}\n",
                    f"Total changes: {summary['total']}",
                    f"  • Additions: {summary['adds']}",
                    f"  • Updates: {summary['updates']}",
                    f"  • Deletions: {summary['deletes']}",
                    f"  • Files changed: {summary['files_changed']}",
                    f"  • Entities changed: {summary['entities_changed']}\n"
                ]
                
                # Show sample of changes
                for delta in deltas[:10]:
                    change_icon = {"add": "🟢 +", "update": "🟡 ~", "delete": "🔴 -"}.get(delta.change_type, "•")
                    entity_info = delta.entity_id.split(':')[1] if delta.entity_id and ':' in delta.entity_id else delta.file_path
                    results.append(f"{change_icon} {delta.entity_type}: {entity_info}")
                
                if len(deltas) > 10:
                    results.append(f"\n... and {len(deltas) - 10} more changes")
                
                return '\n'.join(results)
            else:
                # Show recent changes using display method
                return self.graph_rag_kb.display_recent_changes(n=n, style="tree")
            
        except Exception as e:
            return f"Error viewing changes: {str(e)}"


# Export all tools
__all__ = [
    'GraphRAGSearchTool',
    'GraphRAGDependencyTool', 
    'GraphRAGChangesTool'
]
