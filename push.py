#!/usr/bin/env python3
"""
push.py — Robust one-command GitHub auto-push utility.

Stdlib-only. No third-party dependencies. Python 3.10+.

USAGE
-----
    python push.py                          # auto timestamp message
    python push.py "fix product hide bug"   # custom message
    python push.py -m "ci: deploy"          # explicit message flag
    python push.py --force                  # force push (with caution)
    python push.py --verbose                # show every git command
    python push.py --reset                  # nuke .git and reinit (asks confirm)
    python push.py --help                   # full help

FIRST RUN
---------
The script will ask for your GitHub repo URL once and save it to `.push_repo`
(automatically gitignored). After that, just run `python push.py` whenever you
want to push.

AUTHENTICATION
--------------
- HTTPS URL  → Git will prompt for username + Personal Access Token
              (https://github.com/settings/tokens — scope: `repo`)
- SSH URL    → Requires an SSH key registered on GitHub
              (https://github.com/settings/keys)
"""
from __future__ import annotations

import argparse
import datetime as _dt
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Sequence


# ── Configuration ────────────────────────────────────────────────────────────
ROOT = Path(__file__).resolve().parent
REPO_FILE = ROOT / ".push_repo"
GITIGNORE = ROOT / ".gitignore"

# Force UTF-8 everywhere (avoids mojibake on Windows / odd CI containers)
os.environ.setdefault("PYTHONIOENCODING", "utf-8")
os.environ.setdefault("LC_ALL", "C.UTF-8")
os.environ.setdefault("LANG", "C.UTF-8")

# Reconfigure stdio to UTF-8 if possible (Python ≥ 3.7)
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[attr-defined]
    except Exception:  # noqa: BLE001
        pass


# ── Colors (auto-disable when not a TTY or NO_COLOR is set) ──────────────────
class C:
    if (
        sys.stdout.isatty()
        and "NO_COLOR" not in os.environ
        and os.environ.get("TERM") != "dumb"
    ):
        # Enable ANSI on Windows 10+
        if os.name == "nt":
            try:
                import ctypes

                k = ctypes.windll.kernel32
                k.SetConsoleMode(k.GetStdHandle(-11), 7)
            except Exception:  # noqa: BLE001
                pass
        RESET = "\033[0m"
        BOLD = "\033[1m"
        DIM = "\033[2m"
        RED = "\033[31m"
        GREEN = "\033[32m"
        YELLOW = "\033[33m"
        BLUE = "\033[34m"
        MAGENTA = "\033[35m"
        CYAN = "\033[36m"
    else:
        RESET = BOLD = DIM = RED = GREEN = YELLOW = BLUE = MAGENTA = CYAN = ""


def info(msg: str) -> None:
    print(f"{C.CYAN}ℹ{C.RESET}  {msg}")


def ok(msg: str) -> None:
    print(f"{C.GREEN}✓{C.RESET}  {msg}")


def warn(msg: str) -> None:
    print(f"{C.YELLOW}⚠{C.RESET}  {msg}")


def err(msg: str) -> None:
    print(f"{C.RED}✘{C.RESET}  {msg}", file=sys.stderr)


def step(msg: str) -> None:
    print(f"{C.BOLD}{C.BLUE}→{C.RESET} {C.BOLD}{msg}{C.RESET}")


# ── Subprocess wrapper (safe, no shell=True, list-based args) ────────────────
class GitError(RuntimeError):
    """Raised when a git command fails. Carries stdout/stderr."""

    def __init__(self, cmd: Sequence[str], proc: subprocess.CompletedProcess[str]):
        self.cmd = list(cmd)
        self.returncode = proc.returncode
        self.stdout = proc.stdout or ""
        self.stderr = proc.stderr or ""
        super().__init__(
            f"git command failed (exit {proc.returncode}): "
            f"{' '.join(self.cmd)}\n{self.stderr.strip()}"
        )


def run_git(
    args: Sequence[str],
    *,
    check: bool = True,
    capture: bool = True,
    verbose: bool = False,
) -> subprocess.CompletedProcess[str]:
    """
    Run a git command safely (no shell, list-based, UTF-8).

    Args:
        args: git sub-command + flags as a list, e.g. ["status", "--porcelain"]
        check: raise GitError on non-zero exit
        capture: capture stdout/stderr (True for parsing, False to stream live)
        verbose: print the command before running it
    """
    cmd = ["git", *args]
    if verbose:
        print(f"{C.DIM}  $ {' '.join(cmd)}{C.RESET}")

    try:
        proc = subprocess.run(
            cmd,
            cwd=ROOT,
            text=True,
            encoding="utf-8",
            errors="replace",
            capture_output=capture,
            check=False,  # we handle the failure ourselves
        )
    except FileNotFoundError as exc:  # `git` binary not on PATH
        raise SystemExit(
            f"{C.RED}✘{C.RESET}  Git is not installed or not on PATH.\n"
            f"   Install it from https://git-scm.com/downloads and try again."
        ) from exc

    if check and proc.returncode != 0:
        raise GitError(cmd, proc)
    return proc


# ── Domain helpers ───────────────────────────────────────────────────────────
def has_git_dir() -> bool:
    return (ROOT / ".git").exists()


def is_valid_url(url: str) -> bool:
    if not url:
        return False
    return (
        url.startswith(("https://", "http://", "git@", "ssh://"))
        and ".git" in url[-30:]  # heuristic: typical GitHub URL ends in .git
    )


def read_saved_repo_url() -> str | None:
    if REPO_FILE.exists():
        text = REPO_FILE.read_text(encoding="utf-8").strip()
        return text or None
    return None


def save_repo_url(url: str) -> None:
    REPO_FILE.write_text(url + "\n", encoding="utf-8")
    ensure_gitignore_entry(".push_repo")
    ok(f"Saved repo URL → {REPO_FILE.name} (gitignored)")


def ensure_gitignore_entry(entry: str) -> None:
    """Append `entry` to .gitignore if not already present."""
    lines: list[str] = []
    if GITIGNORE.exists():
        lines = GITIGNORE.read_text(encoding="utf-8").splitlines()
    if entry in {ln.strip() for ln in lines}:
        return
    if lines and lines[-1] != "":
        lines.append("")
    lines.append(entry)
    GITIGNORE.write_text("\n".join(lines) + "\n", encoding="utf-8")


def get_remote_url() -> str | None:
    """Return current `origin` URL from git config, or None."""
    if not has_git_dir():
        return None
    proc = run_git(["config", "--get", "remote.origin.url"], check=False)
    return proc.stdout.strip() or None


def ask_repo_url() -> str:
    """Interactively ask the user for their GitHub repo URL."""
    print()
    print(f"{C.BOLD}── First-time setup ──────────────────────────────────{C.RESET}")
    print("Paste your GitHub repository URL. Examples:")
    print(f"  {C.DIM}https://github.com/USER/REPO.git{C.RESET}")
    print(f"  {C.DIM}git@github.com:USER/REPO.git{C.RESET}")
    print(f"{C.BOLD}──────────────────────────────────────────────────────{C.RESET}")
    while True:
        try:
            url = input("Repo URL: ").strip()
        except (EOFError, KeyboardInterrupt):
            raise SystemExit(f"\n{C.RED}✘{C.RESET}  Aborted by user.") from None
        if is_valid_url(url):
            return url
        warn("That doesn't look like a valid Git URL. Try again.")


def confirm(prompt: str) -> bool:
    try:
        ans = input(f"{prompt} [y/N]: ").strip().lower()
    except (EOFError, KeyboardInterrupt):
        return False
    return ans in {"y", "yes"}


def detect_branch() -> str:
    """Return current branch name, or 'main' if detached/empty repo."""
    proc = run_git(["rev-parse", "--abbrev-ref", "HEAD"], check=False)
    branch = (proc.stdout or "").strip()
    if not branch or branch == "HEAD":
        return "main"
    return branch


def has_changes_to_commit(verbose: bool) -> bool:
    """True if there is anything in the working tree to add/commit."""
    proc = run_git(["status", "--porcelain"], verbose=verbose)
    return bool(proc.stdout.strip())


def has_unpushed_commits(branch: str, verbose: bool) -> bool:
    """True if local branch has commits the remote doesn't have."""
    # `git log origin/<branch>..<branch>` — if any output, we have unpushed commits.
    # If origin/<branch> doesn't exist (first push), that's also "unpushed".
    proc = run_git(
        ["log", f"origin/{branch}..{branch}", "--oneline"],
        check=False, verbose=verbose,
    )
    if proc.returncode != 0:
        return True  # remote ref missing → first push needed
    return bool(proc.stdout.strip())


def auto_message() -> str:
    """Generate a default commit message with a UTC timestamp."""
    ts = _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    return f"update: {ts}"


# ── Workflows ────────────────────────────────────────────────────────────────
def initial_push(url: str, message: str, force: bool, verbose: bool) -> None:
    """Initialise a fresh repo + first commit + push to remote."""
    step("Initialising new git repo")
    run_git(["init"], capture=False, verbose=verbose)
    run_git(["branch", "-M", "main"], verbose=verbose)
    run_git(["add", "-A"], verbose=verbose)

    # Use -m flag with explicit list args → safe from any shell metacharacters
    run_git(["commit", "-m", message], capture=False, verbose=verbose)
    run_git(["remote", "add", "origin", url], verbose=verbose)

    step("Pushing to remote (first time may prompt for credentials)")
    args = ["push", "-u", "origin", "main"]
    if force:
        args.append("--force")
    push_with_auth_help(args, verbose=verbose)
    ok("Repository initialised and pushed.")


def normal_push(message: str, force: bool, verbose: bool) -> None:
    """Stage + commit (if changes) + push current branch."""
    branch = detect_branch()

    if has_changes_to_commit(verbose):
        step("Staging and committing changes")
        run_git(["add", "-A"], verbose=verbose)
        run_git(["commit", "-m", message], capture=False, verbose=verbose)
    else:
        info("Working tree clean — nothing new to commit.")
        if not has_unpushed_commits(branch, verbose):
            ok("No changes to push.")
            return
        info("…but there are unpushed commits. Pushing now.")

    step(f"Pushing branch '{branch}'")
    args = ["push", "origin", branch]
    if force:
        args.append("--force-with-lease")  # safer than --force
    push_with_auth_help(args, verbose=verbose)
    ok("Pushed successfully.")


def push_with_auth_help(args: Sequence[str], *, verbose: bool) -> None:
    """
    Run a `git push …`. Always captures stderr so we can detect auth failures
    and offer help, while still streaming the output back to the user.
    """
    cmd = ["git", *args]
    if verbose:
        print(f"{C.DIM}  $ {' '.join(cmd)}{C.RESET}")

    try:
        proc = subprocess.run(
            cmd,
            cwd=ROOT,
            text=True,
            encoding="utf-8",
            errors="replace",
            capture_output=True,
            check=False,
        )
    except FileNotFoundError as exc:  # pragma: no cover
        raise SystemExit(
            f"{C.RED}✘{C.RESET}  Git is not installed or not on PATH."
        ) from exc

    # Echo git's own output so the user sees real-time progress / errors
    if proc.stdout:
        sys.stdout.write(proc.stdout)
    if proc.stderr:
        sys.stderr.write(proc.stderr)

    if proc.returncode == 0:
        return

    # Detect common authentication / permission failure patterns
    blob = (proc.stderr + proc.stdout).lower()
    auth_keywords = (
        "authentication failed",
        "could not read username",
        "could not read password",
        "permission denied",
        "publickey",
        "access denied",
        "403",
        "401",
        "fatal: repository",  # repo-not-found often masquerades as auth
    )
    if any(kw in blob for kw in auth_keywords):
        print()
        err("Push failed — looks like an authentication or permission issue.")
        print(f"{C.YELLOW}How to fix:{C.RESET}")
        print("  • GitHub no longer accepts account passwords for HTTPS git.")
        print("    1. Create a Personal Access Token (PAT):")
        print(f"       {C.CYAN}https://github.com/settings/tokens{C.RESET}")
        print("       → 'Generate new token (classic)' → scope: 'repo' → copy token")
        print("    2. When git asks for your password, paste the PAT.")
        print("  • Or switch the remote to SSH:")
        print(f"    {C.DIM}git remote set-url origin git@github.com:USER/REPO.git{C.RESET}")
        print("    (requires an SSH key registered at https://github.com/settings/keys)")
        print("  • If you typed a wrong repo URL, fix it with:")
        print(f"    {C.DIM}git remote set-url origin <correct-url>{C.RESET}")

    raise GitError(cmd, proc)


def hard_reset() -> None:
    """rm -rf .git and start over (with confirmation)."""
    warn("This will DELETE local .git history (commits, branches, remotes).")
    if not confirm("Are you sure?"):
        raise SystemExit("Aborted.")
    git_dir = ROOT / ".git"
    if git_dir.exists():
        shutil.rmtree(git_dir, ignore_errors=False)
        ok("Removed .git/")
    else:
        info("No .git directory found — nothing to remove.")


# ── CLI ──────────────────────────────────────────────────────────────────────
def parse_args(argv: list[str]) -> argparse.Namespace:
    p = argparse.ArgumentParser(
        prog="push.py",
        description="One-command GitHub auto-push utility.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Examples:\n"
            "  python push.py\n"
            "  python push.py \"fix typo in readme\"\n"
            "  python push.py -m \"feat: add bulk-hide\" --verbose\n"
            "  python push.py --reset\n"
        ),
    )
    p.add_argument(
        "message_pos",
        nargs="?",
        help="Commit message (positional). Falls back to --message or auto timestamp.",
    )
    p.add_argument(
        "-m", "--message",
        help="Commit message (overrides positional argument).",
    )
    p.add_argument(
        "-f", "--force",
        action="store_true",
        help="Force push (uses --force-with-lease for safety on existing repos).",
    )
    p.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="Print every git command before running it.",
    )
    p.add_argument(
        "--reset",
        action="store_true",
        help="Delete .git/ and reinitialise from scratch (asks confirmation).",
    )
    return p.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv if argv is not None else sys.argv[1:])

    # Resolve commit message: --message > positional > auto-timestamp
    message = (args.message or args.message_pos or auto_message()).strip()
    if not message:
        message = auto_message()

    if args.reset:
        hard_reset()

    url = get_remote_url() or read_saved_repo_url()
    if not url:
        url = ask_repo_url()
        save_repo_url(url)
    else:
        # Always make sure .push_repo is gitignored, even if it pre-existed
        # or was created by an older version of this script.
        ensure_gitignore_entry(".push_repo")
        # Persist URL for future runs (helps after `--reset`)
        if not REPO_FILE.exists():
            save_repo_url(url)

    if not has_git_dir():
        initial_push(url, message, args.force, args.verbose)
        return 0

    # Defensive: if .git exists but no `origin` configured, add it back.
    if not get_remote_url():
        info("Remote 'origin' missing — adding it.")
        run_git(["remote", "add", "origin", url], verbose=args.verbose)

    normal_push(message, args.force, args.verbose)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        err("Aborted by user.")
        sys.exit(130)
    except GitError as exc:
        err(str(exc))
        sys.exit(exc.returncode or 1)
    except SystemExit:
        raise
    except Exception as exc:  # noqa: BLE001
        err(f"Unexpected error: {exc}")
        sys.exit(1)
