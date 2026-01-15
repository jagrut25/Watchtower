import os
import logging
from typing import List, Dict, Any, Optional
from github import Github, GithubException, Auth
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger("github_tool")
logging.basicConfig(level=logging.INFO)

class GitHubConnector:
    def __init__(self):
        token = os.getenv("GITHUB_ACCESS_TOKEN")
        auth = Auth.Token(token)
        self.client = Github(auth=auth)

    def fetch_commit_data(self, repo_name: str, commit_sha: str) -> Dict[str, Any]:
        """
        Fetches code changes for a specific commit.
        Filters out images, large files, and deletions.
        """
        logger.info(f"Fetching commit {commit_sha[:7]} from {repo_name}...")
        
        try:
            repo = self.client.get_repo(repo_name)
            commit = repo.get_commit(commit_sha)
            
            relevant_files = []

            for file in commit.files:
                if file.status == "removed":
                    continue

                valid_extensions = ('.py', '.js', '.ts', '.java', '.md', '.txt', '.html', '.css')
                if not file.filename.endswith(valid_extensions):
                    continue

                patch_content = file.patch or ""
                if len(patch_content) > 6000: # ~1500 tokens
                    logger.warning(f"Skipping {file.filename}: File too large ({len(patch_content)} chars)")
                    continue
                
                relevant_files.append({
                    "filename": file.filename,
                    "patch": patch_content,
                    "status": file.status,
                    "raw_url": file.raw_url
                })

            return {
                "author": commit.commit.author.name,
                "message": commit.commit.message,
                "changes": relevant_files
            }

        except GithubException as e:
            logger.error(f" GitHub API Error: {e}")
            return {"error": str(e)}

    def create_pr(self, repo_name: str, base_branch: str, head_branch: str, title: str, body: str, file_updates: List[Dict]):
        """
        Creates a new branch, commits the docs, and opens a Pull Request.
        """
        try:
            repo = self.client.get_repo(repo_name)

            source = repo.get_branch(base_branch)
            ref_name = f"refs/heads/{head_branch}"
            try:
                repo.create_git_ref(ref=ref_name, sha=source.commit.sha)
                logger.info(f"Created branch: {head_branch}")
            except GithubException:
                logger.warning(f"Branch {head_branch} already exists. Using existing one.")

            for update in file_updates:
                try:
                    contents = repo.get_contents(update['path'], ref=head_branch)
                    repo.update_file(
                        path=update['path'],
                        message=f"docs: update {update['path']}",
                        content=update['content'],
                        sha=contents.sha,
                        branch=head_branch
                    )
                except GithubException:
                    repo.create_file(
                        path=update['path'],
                        message=f"docs: create {update['path']}",
                        content=update['content'],
                        branch=head_branch
                    )

            pr = repo.create_pull(
                title=title,
                body=body,
                head=head_branch,
                base=base_branch
            )
            logger.info(f" PR Created: {pr.html_url}")
            return pr.html_url

        except GithubException as e:
            logger.error(f" Failed to create PR: {e}")
            return None

github_tool = GitHubConnector()