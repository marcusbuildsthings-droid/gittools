# gittools-cli

A small collection of **safe, agent-friendly git helper commands**.

- Predictable CLI
- JSON output (`--json`)
- No interactive prompts

For AI agents, see **SKILL.md**.

## Install

```bash
pip install gittools-cli
```

## Commands

```bash
gittools status [PATH]
gittools info [PATH]
gittools branch [PATH]
gittools tags [PATH]
gittools changed [PATH] [--base BASE]
gittools clean-check [PATH]
```

## Examples

```bash
gittools status --json

gittools info .

gittools changed . --base origin/main
```
