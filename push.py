#!/usr/bin/env python3
"""
push.py — One-command git push helper for AZ Distribution.

Usage:
    python push.py                    # commit message: "update"
    python push.py "your message"     # custom commit message
    python push.py --reset            # nuclear: rm -rf .git and reinit (with confirmation)

First-time setup:
    The script will ask for your GitHub repo URL once and remember it
    (saved in `.push_repo` next to this file, gitignored).

After that, just run:
    python push.py "your commit message"
"""
import os
import sys
import subprocess
from pathlib import Path

# Run from the directory this script lives in
ROOT = Path(__file__).resolve().parent
os.chdir(ROOT)

REPO_FILE = ROOT / ".push_repo"  # stores the GitHub remote URL


# ── helpers ──────────────────────────────────────────────────────────────────
def run(cmd, check=True, capture=False):
    """Run a shell command. Return CompletedProcess. Print the cmd."""
    print(f"  $ {cmd}")
    return subprocess.run(
        cmd, shell=True, check=check, text=True,
        capture_output=capture,
    )


def has_git():
    return (ROOT / ".git").exists()


def get_remote_url():
    """Try git config first; fall back to .push_repo file; else None."""
    if has_git():
        r = subprocess.run(
            "git config --get remote.origin.url",
            shell=True, text=True, capture_output=True,
        )
        if r.returncode == 0 and r.stdout.strip():
            return r.stdout.strip()
    if REPO_FILE.exists():
        return REPO_FILE.read_text().strip() or None
    return None


def ask_repo_url():
    """Ask the user for their GitHub repo URL once and persist it."""
    print("\n──────────────────────────────────────────────────────")
    print(" First-time setup — Enter your GitHub repository URL.")
    print(" Examples:")
    print("   https://github.com/USER/REPO.git")
    print("   git@github.com:USER/REPO.git")
    print("──────────────────────────────────────────────────────")
    url = input("Repo URL: ").strip()
    if not url:
        print("✘ No URL given. Aborting.")
        sys.exit(1)
    REPO_FILE.write_text(url + "\n")
    print(f"✓ Saved → {REPO_FILE.name}")
    return url


def confirm(prompt):
    return input(f"{prompt} [y/N]: ").strip().lower() in {"y", "yes"}


# ── main flows ───────────────────────────────────────────────────────────────
def hard_reset():
    """rm -rf .git and reinit from scratch (nuclear option)."""
    if not confirm("⚠  This will DELETE local git history. Continue?"):
        sys.exit(0)
    run("rm -rf .git")
    print("✓ Removed .git")


def initial_setup(url):
    """git init + remote + first commit + push."""
    print("\n→ Initialising new git repo …")
    run("git init")
    run("git branch -M main")
    run("git add .")
    run('git commit -m "initial"')
    run(f"git remote add origin {url}")
    print("\n→ Pushing to remote (first time may prompt for credentials)…")
    run("git push -u origin main --force")
    print("\n✓ Done. Repository initialised and pushed.")


def normal_push(message):
    """Stage, commit, push. Skips commit if nothing changed."""
    # Stage everything
    run("git add -A")

    # Anything to commit?
    diff = subprocess.run(
        "git diff --cached --quiet", shell=True
    ).returncode
    if diff == 0:
        print("• No changes staged — nothing to commit.")
    else:
        run(f'git commit -m "{message}"')

    # Determine current branch (default to main)
    br = subprocess.run(
        "git rev-parse --abbrev-ref HEAD",
        shell=True, text=True, capture_output=True,
    )
    branch = br.stdout.strip() or "main"

    print(f"\n→ Pushing branch '{branch}' …")
    run(f"git push origin {branch}")
    print("\n✓ Pushed successfully.")


# ── entry ────────────────────────────────────────────────────────────────────
def main():
    args = sys.argv[1:]

    # --reset flag
    if args and args[0] in {"--reset", "-r"}:
        hard_reset()
        args = args[1:]  # message may follow

    message = args[0] if args else "update"

    url = get_remote_url() or ask_repo_url()

    if not has_git():
        initial_setup(url)
    else:
        # Ensure remote is set (recovers if user manually deleted it)
        if "remote.origin.url" not in subprocess.run(
            "git config --list", shell=True, text=True, capture_output=True
        ).stdout:
            run(f"git remote add origin {url}")
        normal_push(message)


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as e:
        print(f"\n✘ Command failed (exit {e.returncode}). See output above.")
        sys.exit(e.returncode)
    except KeyboardInterrupt:
        print("\n✘ Aborted by user.")
        sys.exit(130)
