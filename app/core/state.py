from typing import TypedDict, List, Optional

class AgentState(TypedDict):
    repo_name: str
    commit_sha: str
    commit_message: str
    author: str
    file_changes: List[dict]
    generated_docs: str
    pr_url: str
    status: str