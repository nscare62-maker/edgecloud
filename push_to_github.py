"""
GitHub Repository Publisher
Usage:
  python push_to_github.py <GITHUB_TOKEN>
"""

import sys
import os
import dulwich.porcelain as porcelain
from dulwich.repo import Repo

def push_repo(token: str):
    repo_path = os.path.dirname(os.path.abspath(__file__))
    repo = Repo(repo_path)
    remote_url = f"https://{token.strip()}@github.com/nscare62-maker/med-1.git"
    
    print("[INFO] Pushing main branch to https://github.com/nscare62-maker/med-1.git ...")
    try:
        porcelain.push(
            repo,
            remote_location=remote_url,
            refspecs="refs/heads/main:refs/heads/main",
            force=True
        )
        print("[SUCCESS] Repository successfully pushed to GitHub!")
        print("View your repo at: https://github.com/nscare62-maker/med-1")
    except Exception as e:
        print(f"[ERROR] Push failed: {e}")

if __name__ == "__main__":
    if len(sys.argv) > 1:
        push_repo(sys.argv[1])
    else:
        token = input("Enter your GitHub Personal Access Token (with repo scope): ").strip()
        if token:
            push_repo(token)
        else:
            print("No token provided.")

