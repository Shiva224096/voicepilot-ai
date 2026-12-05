"""Publish VoicePilot AI as a free public Hugging Face Space (Docker) in one command.

Needs only Python. Steps:
  1. Create a free account at https://huggingface.co/join
  2. Create a token with "Write" access at https://huggingface.co/settings/tokens
  3. From the project folder run (PowerShell):
        backend\\.venv\\Scripts\\python.exe -m pip install huggingface_hub
        $env:HF_TOKEN = "hf_..."              # your token
        $env:GEMINI_API_KEY = "AIza..."       # optional; without it the offline engine answers
        backend\\.venv\\Scripts\\python.exe backend\\scripts\\deploy_huggingface.py
  The script prints the public https:// link (it takes ~3-5 minutes to build the first time).
  Re-run it any time to publish code changes.
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
IGNORE = ["**/node_modules/**", "**/.venv/**", "**/__pycache__/**", "**/*.db", "**/.env", "**/reports/**",
          "**/.pytest_cache/**", "frontend/dist/**", "docs/**", "dummy-data/**", "*.zip", "*.pdf"]


def main() -> int:
    try:
        from huggingface_hub import HfApi
    except ImportError:
        print("Install the uploader first:  python -m pip install huggingface_hub")
        return 1
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--space", default="voicepilot-ai", help="Space name (default: voicepilot-ai)")
    p.add_argument("--private", action="store_true", help="Make the Space private (only you can open it)")
    a = p.parse_args()

    token = os.getenv("HF_TOKEN", "").strip()
    if not token:
        print("Set HF_TOKEN to a Hugging Face token with write access (https://huggingface.co/settings/tokens).")
        return 1
    api = HfApi(token=token)
    user = api.whoami()["name"]
    repo_id = f"{user}/{a.space}"
    print(f"Creating/updating Space {repo_id} ...")
    api.create_repo(repo_id, repo_type="space", space_sdk="docker", private=a.private, exist_ok=True)

    for k in ("GEMINI_API_KEY",):
        if os.getenv(k):
            api.add_space_secret(repo_id, k, os.environ[k])
            print(f"  secret {k} set")
    api.add_space_secret(repo_id, "SECRET_KEY", os.urandom(32).hex())
    for k, default in (("PUBLIC_DEMO", "true"), ("GEMINI_DAILY_LIMIT", "300"), ("DEMO_RESET_HOURS", "6"),
                       ("GEMINI_MODEL", "gemini-2.5-flash")):
        api.add_space_variable(repo_id, k, os.getenv(k, default))

    print("Uploading code ...")
    api.upload_folder(folder_path=str(ROOT), repo_id=repo_id, repo_type="space", ignore_patterns=IGNORE,
                      commit_message="Deploy VoicePilot AI")
    sub = repo_id.replace("/", "-").replace("_", "-").replace(".", "-").lower()
    print("\nDone. The Space is building (first build ~3-5 min).")
    print(f"  Build logs : https://huggingface.co/spaces/{repo_id}")
    print(f"  Public app : https://{sub}.hf.space   <- share this link; it works on phones incl. the microphone")
    return 0


if __name__ == "__main__":
    sys.exit(main())
