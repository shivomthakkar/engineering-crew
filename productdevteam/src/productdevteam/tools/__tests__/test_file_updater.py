"""
Test runner and examples for FileUpdaterTool.

This file demonstrates how to use the FileUpdaterTool and can be run directly.
"""

from ..file_updater import FileUpdaterTool, Hunk
import tempfile
import os


def example_1_update_specific_lines():
    """Example: Update lines 50-55 in a 100-line file"""
    print("=" * 60)
    print("Example 1: Update specific lines in a large file")
    print("=" * 60)
    
    with tempfile.TemporaryDirectory() as temp_dir:
        tool = FileUpdaterTool(base_directory=temp_dir)
        
        # Create a 100-line file
        file_path = "large_file.py"
        full_path = os.path.join(temp_dir, file_path)
        
        lines = [f"line_{i} = {i}\n" for i in range(1, 101)]
        with open(full_path, 'w') as f:
            f.writelines(lines)
        
        print(f"\nCreated file with 100 lines")
        
        # Update lines 50-52 with context
        old_content = "".join(lines[48:53])  # lines 49-53 for context
        new_content = "".join(lines[48:50]) + "line_51 = 'MODIFIED'\nline_52 = 'MODIFIED'\n" + lines[52]
        
        result = tool._run(
            file_path=file_path,
            mode="update",
            hunks=[Hunk(old_content=old_content, new_content=new_content)]
        )
        
        print(f"\n{result}")
        
        # Show the changed section
        with open(full_path, 'r') as f:
            content = f.readlines()
            print(f"\nLines 49-53 after update:")
            print("".join(content[48:53]))


def example_2_multiple_hunks():
    """Example: Apply multiple hunks to different sections"""
    print("\n" + "=" * 60)
    print("Example 2: Multiple hunks in one operation")
    print("=" * 60)
    
    with tempfile.TemporaryDirectory() as temp_dir:
        tool = FileUpdaterTool(base_directory=temp_dir)
        
        file_path = "app.py"
        full_path = os.path.join(temp_dir, file_path)
        
        initial = """import os

def function1():
    return 1

def function2():
    return 2

def main():
    print('Hello')
"""
        
        with open(full_path, 'w') as f:
            f.write(initial)
        
        result = tool._run(
            file_path=file_path,
            mode="update",
            hunks=[
                Hunk(
                    old_content="import os",
                    new_content="import os\nimport sys\nimport json"
                ),
                Hunk(
                    old_content="def function1():\n    return 1",
                    new_content="def function1():\n    # Updated function\n    return 100"
                ),
                Hunk(
                    old_content="def main():\n    print('Hello')",
                    new_content="def main():\n    print('Hello, World!')\n    sys.exit(0)"
                )
            ]
        )
        
        print(f"\n{result}")
        
        print(f"\nFinal content:")
        with open(full_path, 'r') as f:
            print(f.read())


def example_3_ast_validation():
    """Example: AST validation prevents invalid Python"""
    print("\n" + "=" * 60)
    print("Example 3: AST validation")
    print("=" * 60)
    
    with tempfile.TemporaryDirectory() as temp_dir:
        tool = FileUpdaterTool(base_directory=temp_dir)
        
        # Try to create file with invalid syntax
        result = tool._run(
            file_path="invalid.py",
            mode="write",
            hunks=[Hunk(
                old_content="",
                new_content="def broken(\n    missing colon"
            )]
        )
        
        print(f"\nAttempting to write invalid Python:")
        print(result)
        
        # Now write valid Python
        result = tool._run(
            file_path="valid.py",
            mode="write",
            hunks=[Hunk(
                old_content="",
                new_content="def valid():\n    return True\n"
            )]
        )
        
        print(f"\nWriting valid Python:")
        print(result)


def example_4_duplicate_detection():
    """Example: Duplicate content detection"""
    print("\n" + "=" * 60)
    print("Example 4: Duplicate content detection")
    print("=" * 60)
    
    with tempfile.TemporaryDirectory() as temp_dir:
        tool = FileUpdaterTool(base_directory=temp_dir)
        
        file_path = "duplicates.py"
        full_path = os.path.join(temp_dir, file_path)
        
        content = "print('hello')\nprint('world')\n"
        with open(full_path, 'w') as f:
            f.write(content)
        
        # Try to add duplicate content
        result = tool._run(
            file_path=file_path,
            mode="update",
            hunks=[Hunk(
                old_content="print('world')",
                new_content="print('hello')"  # Already exists
            )]
        )
        
        print(f"\n{result}")


def example_5_file_restrictions():
    """Example: Restricting tool to specific files"""
    print("\n" + "=" * 60)
    print("Example 5: File restrictions")
    print("=" * 60)
    
    with tempfile.TemporaryDirectory() as temp_dir:
        tool = FileUpdaterTool(
            base_directory=temp_dir,
            file_names=["config.py", "settings.py"]
        )
        
        # Try to write to a non-allowed file
        result = tool._run(
            file_path="other.py",
            mode="write",
            hunks=[Hunk(old_content="", new_content="content")]
        )
        
        print(f"\nAttempting to write to non-allowed file:")
        print(result)
        
        # Write to an allowed file
        result = tool._run(
            file_path="config.py",
            mode="write",
            hunks=[Hunk(old_content="", new_content="CONFIG = True\n")]
        )
        
        print(f"\nWriting to allowed file:")
        print(result)


def run_all_examples():
    """Run all examples"""
    example_1_update_specific_lines()
    example_2_multiple_hunks()
    example_3_ast_validation()
    example_4_duplicate_detection()
    example_5_file_restrictions()
    
    print("\n" + "=" * 60)
    print("All examples completed!")
    print("=" * 60)


if __name__ == "__main__":
    run_all_examples()
