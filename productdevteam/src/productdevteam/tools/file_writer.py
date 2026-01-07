"""
File Writer Tool for writing files to a specific base directory.

This tool provides a simple file writing capability that restricts
all file operations to a specified base directory for security and organization.
"""

import os
from crewai.tools import BaseTool
from pydantic import BaseModel, Field
from typing import Optional, Literal, List


class FileWriterSchema(BaseModel):
    """Input schema for FileWriterTool."""
    filename: str = Field(
        ...,
        description="Name of the file to write (can include subdirectories relative to base directory)"
    )
    content: str = Field(
        ...,
        description="Content to write to the file"
    )
    mode: Literal["create", "append"] = Field(
        default="create",
        description="Mode for writing: 'create' creates/overwrites file, 'append' adds to existing file (fails if file doesn't exist)"
    )


class FileWriterTool(BaseTool):
    """
    Tool for writing/appending to files to a specific base directory.
    
    All file paths are relative to the base directory specified during initialization.
    This ensures files are only written to the intended output location.
    
    Features:
    - Writes files to a specific base directory
    - Creates necessary subdirectories automatically
    - Supports two modes: 'create' (creates/overwrites) and 'append' (adds to existing)
    - Prevents writing outside base directory (security)
    
    Usage Examples:
        # Create a new file (or overwrite existing)
        tool = FileWriterTool(base_directory="./output")
        result = tool._run(
            filename="project/README.md",
            content="# Project Documentation\\n\\nThis is the readme.",
            mode="create"
        )
        
        # Append to an existing file
        result = tool._run(
            filename="project/README.md",
            content="\\n\\n## Additional Section",
            mode="append"
        )
    """
    
    name: str = "File Writer"
    description: str = (
        "Writes/Appends content to a file within the specified base directory. "
        "Provide the filename (relative to base directory), content, and mode. "
        "Mode 'create' creates/overwrites the file. Mode 'append' adds content to existing file (fails if file doesn't exist). "
        "Creates necessary subdirectories automatically. "
        "All paths are relative to the base directory for security."
    )
    args_schema: type[BaseModel] = FileWriterSchema
    base_directory: str = Field(
        default="./output",
        description="Base directory where all files will be written"
    )
    file_names: List[str] = []
    
    def __init__(self, base_directory: str = "./output", file_names: Optional[List[str]] = None, **kwargs):
        """
        Initialize the FileWriterTool.
        
        Args:
            base_directory: Base directory path where all files will be written.
                           All file paths will be relative to this directory.
            file_names: Optional list of specific file names. If provided (non-empty), the tool can only write to files in this list. Empty list or None means no restriction.
            **kwargs: Additional arguments passed to BaseTool
        """
        super().__init__(**kwargs)
        self.base_directory = os.path.abspath(base_directory)
        self.file_names = file_names if file_names is not None else []
        
        # Create base directory if it doesn't exist
        os.makedirs(self.base_directory, exist_ok=True)
    
    def _resolve_path(self, filename: str) -> str:
        """
        Resolve the filename against the base directory and ensure it's within base directory.
        
        Args:
            filename: The filename (relative to base directory)
            
        Returns:
            The resolved absolute path
            
        Raises:
            ValueError: If the resolved path is outside the base directory
        """
        # Join with base directory
        resolved_path = os.path.abspath(os.path.join(self.base_directory, filename))
        
        # Security check: ensure resolved path is within base directory
        if not resolved_path.startswith(self.base_directory):
            raise ValueError(
                f"Security error: Attempted to write outside base directory. "
                f"File: {filename}, Base: {self.base_directory}"
            )
        
        return resolved_path
    
    def _run(
        self,
        filename: str,
        content: str,
        mode: Literal["create", "append"] = "create"
    ) -> str:
        """
        Write content to a file within the base directory.
        
        Args:
            filename: Name of the file to write (relative to base directory)
            content: Content to write to the file
            mode: Write mode - 'create' creates/overwrites, 'append' adds to existing file
            
        Returns:
            Success message with file details
        """
        try:
            # If file_names list is set and non-empty, validate that the filename matches one of the allowed files
            if self.file_names:
                # Normalize paths for comparison - extract just the filename
                provided_file = os.path.basename(filename)
                if provided_file not in self.file_names:
                    return f"❌ Error: This tool is restricted to files {self.file_names}. Cannot write to '{provided_file}'"
            
            # Resolve the file path
            resolved_path = self._resolve_path(filename)
            
            # Handle append mode
            if mode == "append":
                if not os.path.exists(resolved_path):
                    return (
                        f"❌ Cannot append: File does not exist: {resolved_path}\n"
                        f"   Use mode='create' to create the file first."
                    )
                
                # Read existing content
                with open(resolved_path, 'r', encoding='utf-8') as f:
                    existing_content = f.read()
                
                # Append new content
                full_content = existing_content + content
                
                # Write back
                with open(resolved_path, 'w', encoding='utf-8') as f:
                    f.write(full_content)
                
                # Calculate stats
                file_size = len(full_content.encode('utf-8'))
                lines_total = full_content.count('\n') + (1 if full_content and not full_content.endswith('\n') else 0)
                lines_added = content.count('\n') + (1 if content and not content.endswith('\n') else 0)
                
                return (
                    f"✅ Appended to file: {resolved_path}\n"
                    f"   Lines added: {lines_added}\n"
                    f"   Total lines: {lines_total}\n"
                    f"   Total size: {file_size:,} bytes\n"
                    f"   Relative path: {os.path.relpath(resolved_path, self.base_directory)}"
                )
            
            # Handle create mode
            else:  # mode == "create"
                # Create directory structure if needed
                directory = os.path.dirname(resolved_path)
                if directory:
                    os.makedirs(directory, exist_ok=True)
                
                # Determine if this is creating or overwriting
                file_exists = os.path.exists(resolved_path)
                action = "Overwrote" if file_exists else "Created"
                
                # Write the file
                with open(resolved_path, 'w', encoding='utf-8') as f:
                    f.write(content)
                
                # Calculate stats
                file_size = len(content.encode('utf-8'))
                lines = content.count('\n') + (1 if content and not content.endswith('\n') else 0)
                
                return (
                    f"✅ {action} file: {resolved_path}\n"
                    f"   Lines: {lines}\n"
                    f"   Size: {file_size:,} bytes\n"
                    f"   Relative path: {os.path.relpath(resolved_path, self.base_directory)}"
                )
            
        except ValueError as e:
            # Security error
            return f"❌ Security error: {str(e)}"
        except Exception as e:
            return f"❌ Error writing file: {str(e)}"


# Export the tool
__all__ = ['FileWriterTool']
