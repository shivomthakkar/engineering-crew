#!/usr/bin/env python
import sys
import warnings
import base64
from pathlib import Path
from typing import Optional, List

from datetime import datetime
import json

from productdevteam.crew import ProductDevTeam

warnings.filterwarnings("ignore", category=SyntaxWarning, module="pysbd")

OUTPUT_FORMAT = """
{
      "ImplementationPlan": {
        "Steps": [
          {
            "StepNumber": 1,
            "Description": "[Detailed description of the step]",
            "FileName": "[File name to edit/create]",
            "FilePath": "[Path to the file relative to project root]",
            "Dependencies": "[Interlinked dependencies, if any]",
            "Notes": "[Additional notes or guidelines]"
          },
          {
            "StepNumber": 2,
            "Description": "[Detailed description of the step]",
            "FileName": "[File name to edit/create]",
            "FilePath": "[Path to the file relative to project root]",
            "Dependencies": "[Interlinked dependencies, if any]",
            "Notes": "[Additional notes or guidelines]"
          }
          // Repeat for all steps
        ]
      }
    }

    SAMPLE:
    {
      "ImplementationPlan": {
        "Steps": [
          {
            "StepNumber": 1,
            "Description": "Update the user authentication module to support multi-factor authentication.",
            "FileName": "authentication.js",
            "FilePath": "src/auth/authentication.js",
            "Dependencies": "Database schema update for storing MFA settings",
            "Notes": "Ensure backward compatibility with existing authentication methods."
          },
          {
            "StepNumber": 2,
            "Description": "Modify the frontend login page to include an MFA prompt.",
            "FileName": "login.html",
            "FilePath": "src/frontend/login.html",
            "Dependencies": "Backend API for verifying MFA codes",
            "Notes": "Test the UI on multiple browsers for compatibility."
          }
        ]
      }
    }
"""

def encode_image(image_path: str) -> str:
    """
    Encode an image file to base64 string.
    
    Args:
        image_path: Path to the image file
        
    Returns:
        Base64 encoded string of the image
    """
    with open(image_path, "rb") as image_file:
        return base64.b64encode(image_file.read()).decode('utf-8')

def prepare_images(image_paths: Optional[List[str]] = None) -> str:
    """
    Prepare images for crew input by encoding them to base64.
    
    Args:
        image_paths: List of paths to image files
        
    Returns:
        Formatted string with image data, or "No images provided" if no images
    """
    if not image_paths:
        return "No images provided"
    
    images = []
    for path in image_paths:
        if Path(path).exists():
            try:
                encoded = encode_image(path)
                images.append({
                    "path": path,
                    "filename": Path(path).name,
                    "data": encoded
                })
                print(f"Successfully encoded image: {path}")
            except Exception as e:
                print(f"Warning: Failed to encode image {path}: {e}")
        else:
            print(f"Warning: Image not found: {path}")
    
    if not images:
        return "No images provided"
    
    # Format images as a readable string for the task description
    result = f"Images provided ({len(images)}):\n"
    for img in images:
        result += f"- {img['filename']} (path: {img['path']})\n"
    
    return result

def run():
    """
    Run the ProductDevFlow.
    """
    
    inputs = {}
    with open('inputs-git.json', 'r') as f:
        inputs = json.load(f)
        
        # Prepare images if provided
        inputs['images'] = prepare_images(inputs.get('images', None))
        
        # Set default flags if not provided
        inputs.setdefault('include_frontend', True)
        inputs.setdefault('include_backend', True)
        inputs.setdefault('include_design', True)
        inputs.setdefault('include_code_review', True)
    
    try:
        # ProductDevTeam(output_directory=inputs.get('output_directory', './output')).build_graph_rag_kb_from_repo(owner="shivomthakkar", repo="crew_ui", branch="main")
        # ProductDevTeam(output_directory=inputs.get('output_directory', './output')).solution_builder_crew().kickoff(inputs=inputs)
        # ProductDevTeam(output_directory=inputs.get('output_directory', './output')).scrum_crew().kickoff(inputs=inputs)
        ProductDevTeam(output_directory=inputs.get('output_directory', './output'), enable_graph_rag=True).python_crew().kickoff(inputs=inputs)
    except Exception as e:
        raise Exception(f"An error occurred while running the flow: {e}")


# def train():
#     """
#     Train the crew for a given number of iterations.
#     """
#     inputs = {
#         "topic": "AI LLMs",
#         'current_year': str(datetime.now().year)
#     }
#     try:
#         ProductDevTeam().solution_builder_crew().train(n_iterations=int(sys.argv[1]), filename=sys.argv[2], inputs=inputs)

#     except Exception as e:
#         raise Exception(f"An error occurred while training the crew: {e}")

# def replay():
#     """
#     Replay the crew execution from a specific task.
#     """
#     try:
#         ProductDevTeam().solution_builder_crew().replay(task_id=sys.argv[1])

#     except Exception as e:
#         raise Exception(f"An error occurred while replaying the crew: {e}")

# def test():
#     """
#     Test the crew execution and returns the results.
#     """
#     inputs = {
#         "topic": "AI LLMs",
#         "current_year": str(datetime.now().year)
#     }
    
#     try:
#         ProductDevTeam().solution_builder_crew().test(n_iterations=int(sys.argv[1]), eval_llm=sys.argv[2], inputs=inputs)

#     except Exception as e:
#         raise Exception(f"An error occurred while testing the crew: {e}")
