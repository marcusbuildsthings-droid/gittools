# gittools-cli (SKILL)

Agent-friendly git helper CLI with consistent output and safe defaults.

## Install

```bash
pip install gittools-cli
```

## Global flags
- `--json` : machine-readable output
- `--no-color` : disable ANSI colors

## Commands

### `gittools status [PATH]`
Show short status for repo.

JSON schema:
```json
{
  "path": "string",
  "is_repo": true,
  "branch": "string|null",
  "ahead": 0,
  "behind": 0,
  "staged": 0,
  "unstaged": 0,
  "untracked": 0,
  "clean": true
}
```

### `gittools info [PATH]`
Basic repo metadata.

JSON schema:
```json
{
  "path": "string",
  "is_repo": true,
  "root": "string",
  "branch": "string|null",
  "head": "string|null",
  "remote": {
    "name": "string|null",
    "url": "string|null"
  }
}
```

### `gittools branch [PATH]`
List local branches.

JSON schema:
```json
{
  "path": "string",
  "branches": [
    {"name": "string", "current": true}
  ]
}
```

### `gittools tags [PATH]`
List tags.

JSON schema:
```json
{
  "path": "string",
  "tags": ["string"]
}
```

### `gittools changed [PATH] --base BASE`
List changed files compared to base (default: `HEAD~1`).

JSON schema:
```json
{
  "path": "string",
  "base": "string",
  "files": [
    {"path": "string", "status": "A|M|D|R|C|U"}
  ]
}
```

### `gittools clean-check [PATH]`
Exit code 0 if clean, 1 if dirty.

JSON schema:
```json
{
  "path": "string",
  "clean": true,
  "staged": 0,
  "unstaged": 0,
  "untracked": 0
}
```

## Exit codes
- `0` success
- `1` repo dirty (for `clean-check`) or generic error
- `2` not a git repo

## Common agent patterns

- Ensure workspace is clean before automation:
```bash
gittools clean-check . --json
```

- Get branch + ahead/behind to decide whether to pull:
```bash
gittools status . --json
```
