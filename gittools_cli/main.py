import json
import os
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Optional

import click


def _run_git(args: list[str], cwd: Path) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", *args],
        cwd=str(cwd),
        capture_output=True,
        text=True,
        check=False,
    )


def _is_repo(path: Path) -> bool:
    cp = _run_git(["rev-parse", "--is-inside-work-tree"], path)
    return cp.returncode == 0 and cp.stdout.strip() == "true"


def _repo_root(path: Path) -> Optional[Path]:
    cp = _run_git(["rev-parse", "--show-toplevel"], path)
    if cp.returncode != 0:
        return None
    return Path(cp.stdout.strip())


def _head_sha(path: Path) -> Optional[str]:
    cp = _run_git(["rev-parse", "HEAD"], path)
    if cp.returncode != 0:
        return None
    return cp.stdout.strip() or None


def _current_branch(path: Path) -> Optional[str]:
    cp = _run_git(["rev-parse", "--abbrev-ref", "HEAD"], path)
    if cp.returncode != 0:
        return None
    b = cp.stdout.strip()
    if b == "HEAD":
        return None
    return b


def _upstream_counts(path: Path) -> tuple[int, int]:
    cp = _run_git(["rev-list", "--left-right", "--count", "@{upstream}...HEAD"], path)
    if cp.returncode != 0:
        return 0, 0
    parts = cp.stdout.strip().split()
    if len(parts) != 2:
        return 0, 0
    behind = int(parts[0])
    ahead = int(parts[1])
    return ahead, behind


def _porcelain_status(path: Path) -> list[str]:
    cp = _run_git(["status", "--porcelain"], path)
    if cp.returncode != 0:
        return []
    lines = [ln for ln in cp.stdout.splitlines() if ln.strip()]
    return lines


@dataclass
class Ctx:
    json: bool
    no_color: bool


@click.group(context_settings={"help_option_names": ["-h", "--help"]})
@click.option("--json", "json_out", is_flag=True, help="Output JSON")
@click.option("--no-color", is_flag=True, help="Disable ANSI colors")
@click.pass_context
def cli(ctx: click.Context, json_out: bool, no_color: bool):
    """Agent-friendly git helper commands."""
    ctx.obj = Ctx(json=json_out, no_color=no_color)


def _echo(ctx: Ctx, data: Any, human: str):
    if ctx.json:
        click.echo(json.dumps(data, indent=2, sort_keys=False))
    else:
        click.echo(human)


def _path_arg(path: str | None) -> Path:
    return Path(path or os.getcwd()).expanduser().resolve()


@cli.command()
@click.argument("path", required=False)
@click.pass_obj
def info(ctx: Ctx, path: str | None):
    p = _path_arg(path)
    if not _is_repo(p):
        data = {"path": str(p), "is_repo": False}
        _echo(ctx, data, f"Not a git repo: {p}")
        raise SystemExit(2)

    root = _repo_root(p)
    branch = _current_branch(p)
    head = _head_sha(p)

    remote_name = None
    remote_url = None
    cp = _run_git(["remote"], p)
    if cp.returncode == 0:
        remotes = [r.strip() for r in cp.stdout.splitlines() if r.strip()]
        if remotes:
            remote_name = remotes[0]
            cp2 = _run_git(["remote", "get-url", remote_name], p)
            if cp2.returncode == 0:
                remote_url = cp2.stdout.strip() or None

    data = {
        "path": str(p),
        "is_repo": True,
        "root": str(root) if root else None,
        "branch": branch,
        "head": head,
        "remote": {"name": remote_name, "url": remote_url},
    }

    human = f"root={data['root']} branch={branch or 'DETACHED'} head={head}"
    if remote_name:
        human += f" remote={remote_name}"
    _echo(ctx, data, human)


@cli.command()
@click.argument("path", required=False)
@click.pass_obj
def status(ctx: Ctx, path: str | None):
    p = _path_arg(path)
    if not _is_repo(p):
        data = {"path": str(p), "is_repo": False}
        _echo(ctx, data, f"Not a git repo: {p}")
        raise SystemExit(2)

    branch = _current_branch(p)
    ahead, behind = _upstream_counts(p)
    lines = _porcelain_status(p)

    staged = 0
    unstaged = 0
    untracked = 0
    for ln in lines:
        x, y = ln[0], ln[1]
        if x == "?" and y == "?":
            untracked += 1
            continue
        if x != " ":
            staged += 1
        if y != " ":
            unstaged += 1

    clean = (staged + unstaged + untracked) == 0

    data = {
        "path": str(p),
        "is_repo": True,
        "branch": branch,
        "ahead": ahead,
        "behind": behind,
        "staged": staged,
        "unstaged": unstaged,
        "untracked": untracked,
        "clean": clean,
    }

    human = f"{branch or 'DETACHED'} ahead={ahead} behind={behind} staged={staged} unstaged={unstaged} untracked={untracked}"
    if clean:
        human += " (clean)"
    _echo(ctx, data, human)


@cli.command(name="branch")
@click.argument("path", required=False)
@click.pass_obj
def branch_cmd(ctx: Ctx, path: str | None):
    p = _path_arg(path)
    if not _is_repo(p):
        data = {"path": str(p), "is_repo": False}
        _echo(ctx, data, f"Not a git repo: {p}")
        raise SystemExit(2)

    cp = _run_git(["branch", "--format", "%(refname:short)"], p)
    branches = []
    if cp.returncode == 0:
        branches = [b.strip() for b in cp.stdout.splitlines() if b.strip()]

    current = _current_branch(p)
    data = {
        "path": str(p),
        "branches": [{"name": b, "current": (b == current)} for b in branches],
    }
    human = "\n".join([("* " if b == current else "  ") + b for b in branches])
    _echo(ctx, data, human)


@cli.command()
@click.argument("path", required=False)
@click.pass_obj
def tags(ctx: Ctx, path: str | None):
    p = _path_arg(path)
    if not _is_repo(p):
        data = {"path": str(p), "is_repo": False}
        _echo(ctx, data, f"Not a git repo: {p}")
        raise SystemExit(2)

    cp = _run_git(["tag", "--list"], p)
    tags = []
    if cp.returncode == 0:
        tags = [t.strip() for t in cp.stdout.splitlines() if t.strip()]

    data = {"path": str(p), "tags": tags}
    human = "\n".join(tags)
    _echo(ctx, data, human)


@cli.command()
@click.argument("path", required=False)
@click.option("--base", default="HEAD~1", show_default=True, help="Base rev to compare")
@click.pass_obj
def changed(ctx: Ctx, path: str | None, base: str):
    p = _path_arg(path)
    if not _is_repo(p):
        data = {"path": str(p), "is_repo": False}
        _echo(ctx, data, f"Not a git repo: {p}")
        raise SystemExit(2)

    cp = _run_git(["diff", "--name-status", f"{base}...HEAD"], p)
    if cp.returncode != 0:
        data = {"path": str(p), "base": base, "files": [], "error": cp.stderr.strip() or cp.stdout.strip()}
        _echo(ctx, data, f"git diff failed: {data['error']}")
        raise SystemExit(1)

    files = []
    for ln in cp.stdout.splitlines():
        if not ln.strip():
            continue
        parts = ln.split("\t")
        status = parts[0].strip()
        fpath = parts[-1].strip()
        files.append({"path": fpath, "status": status})

    data = {"path": str(p), "base": base, "files": files}
    human = "\n".join([f"{f['status']}\t{f['path']}" for f in files])
    _echo(ctx, data, human)


@cli.command(name="clean-check")
@click.argument("path", required=False)
@click.pass_obj
def clean_check(ctx: Ctx, path: str | None):
    p = _path_arg(path)
    if not _is_repo(p):
        data = {"path": str(p), "is_repo": False}
        _echo(ctx, data, f"Not a git repo: {p}")
        raise SystemExit(2)

    lines = _porcelain_status(p)
    staged = 0
    unstaged = 0
    untracked = 0
    for ln in lines:
        x, y = ln[0], ln[1]
        if x == "?" and y == "?":
            untracked += 1
            continue
        if x != " ":
            staged += 1
        if y != " ":
            unstaged += 1

    clean = (staged + unstaged + untracked) == 0
    data = {
        "path": str(p),
        "clean": clean,
        "staged": staged,
        "unstaged": unstaged,
        "untracked": untracked,
    }
    human = "clean" if clean else f"dirty staged={staged} unstaged={unstaged} untracked={untracked}"
    _echo(ctx, data, human)

    raise SystemExit(0 if clean else 1)


if __name__ == "__main__":
    cli()
