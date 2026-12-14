# Oli & Pi

Oli & Pi is a Codex plugin that helps you understand a codebase and take a change from idea to pull request. Oli guides the workflow and checks in with you at each handoff. Pi takes on delegated tasks in a separate Codex thread and reports back to Oli.

The bundle includes 20 skills covering code explanation, Python and TypeScript, testing, code review, and documentation.

## Install

With the Codex CLI installed, add the GitHub marketplace and install the plugin.

```sh
codex plugin marketplace add victor-capriles/oli-and-pi
codex plugin add oli-and-pi@oli-and-pi
```

Copy [Pi's agent definition](plugin/agents/pi.toml) from the same release to `~/.codex/agents/pi.toml`. Use `.codex/agents/pi.toml` to install Pi for a single project. If you set a custom `CODEX_HOME`, copy the file to its `agents/` directory for a personal install.

## Try it

Start a new Codex chat and ask `$oli /ask How is this repo organized?` Oli uses local code and documentation to answer. Try `$oli /plan` with an agreed feature to have Oli delegate planning to Pi.

| Step | What it does |
| --- | --- |
| `ask` | Explain existing code or documentation. |
| `spec` | Clarify a request and capture the proposed outcome. |
| `plan` | Break agreed work into verifiable steps. |
| `build` | Implement an approved plan one task at a time. |
| `review` | Review the local changes before opening a PR. |
| `ship` | Prepare the PR and follow its CI checks. |

## Update

```sh
codex plugin marketplace upgrade oli-and-pi
codex plugin add oli-and-pi@oli-and-pi
```

Replace your installed Pi definition with the copy from the same release.

## License

Original Oli & Pi material uses the [MIT license](LICENSE).
