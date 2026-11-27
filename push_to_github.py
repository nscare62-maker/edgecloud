"""
GitHub Repository Publisher
Usage:
  Set GITHUB_TOKEN environment variable, or run and enter token securely via prompt.
"""

import getpass
import os
import dulwich.porcelain as porcelain
from dulwich.repo import Repo


def push_repo(token: str, remote_repo: str = "https://github.com/nscare62-maker/edgecloud.git"):
    repo_path = os.path.dirname(os.path.abspath(__file__))
    repo = Repo(repo_path)
    clean_url = remote_repo.replace("https://", "")
    remote_url = f"https://x-access-token:{token.strip()}@{clean_url}"

    print(f"[INFO] Pushing main branch to {remote_repo} ...")
    try:
        porcelain.push(
            repo,
            remote_location=remote_url,
            refspecs="refs/heads/main:refs/heads/main",
        )
        print("[SUCCESS] Repository successfully pushed to GitHub!")
    except Exception as e:
        print(f"[ERROR] Push failed: {e}")


if __name__ == "__main__":
    token = os.getenv("GITHUB_TOKEN", "").strip()
    if not token:
        token = getpass.getpass("Enter your GitHub Personal Access Token (input hidden): ").strip()
    if token:
        push_repo(token)
    else:
        print("No token provided.")
