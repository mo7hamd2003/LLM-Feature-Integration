from pathlib import Path

def load_system_prompt() -> str:
    """Load the system prompt from the prompts/job-v1.md file"""
    project_root = Path(__file__).resolve().parents[2]
    return (project_root / "prompts" / "job-v1.md").read_text()