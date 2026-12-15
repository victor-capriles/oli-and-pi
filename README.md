# Oli & Pi

**Ship fast and reliably with Oli & Pi.** It’s a coding agent workflow that takes you from the first question to a pull request.

Bring a bug report, a rough feature idea, or a piece of code you’re trying to understand. Oli helps you work out what needs to happen and checks in when there’s a decision to make. Pi does the dirty work. It digs into the code, carries out the task, and reports back with what it found, what changed, and how it checked the result.

You can ask a quick question or take a change all the way through planning, building, review, and shipping. The bundle includes 20 skills that help keep changes focused, code readable, and tests tied to the behavior you care about.

## Requirements

Start with the coding assistant you already use. Oli & Pi works with Codex, Claude Code, and GitHub Copilot. Set up the client you plan to use, then follow its install steps below. For Copilot, you can use the Copilot harness in VS Code or the Copilot CLI.

## Install

### Codex

Add the GitHub marketplace and install the plugin.

```sh
codex plugin marketplace add victor-capriles/oli-and-pi
codex plugin add oli-and-pi@oli-and-pi
```

Copy [Pi's agent definition](plugin/agents/pi.toml) from the same release to `~/.codex/agents/pi.toml`. Use `.codex/agents/pi.toml` to install Pi for a single project. If you set a custom `CODEX_HOME`, copy the file to its `agents/` directory for a personal install.

Start a new Codex chat and ask `$oli /ask How is this repo organized?` Oli uses local code and documentation to answer. Try `$oli /plan` with an agreed feature to have Oli delegate planning to Pi.

### Claude Code

Install Oli & Pi from the GitHub marketplace.

```sh
claude plugin install oli-and-pi --marketplace victor-capriles/oli-and-pi
```

Start a new Claude Code session and try `/oli-and-pi:oli /ask How is this repo organized?` The plugin includes Pi. To try delegation, use `/oli-and-pi:oli /plan` with an agreed feature.

### GitHub Copilot

In VS Code, select the **Copilot** harness in Chat or the Agents window. Open **Customizations**, then use **Browse ? Configure Marketplaces** to add `victor-capriles/oli-and-pi`. Find `oli-and-pi` in that marketplace and install it.

From Copilot CLI, install the same package directly from GitHub.

```sh
copilot plugin install victor-capriles/oli-and-pi:plugin
```

Start a fresh session and select **Oli** in the agent picker. In Copilot CLI, open the picker with `/agent`. Ask Oli how your repo is organized, or give it an agreed feature and ask it to plan the work with Pi. The plugin includes both agents.

## Workflow

| Step | What it does |
| --- | --- |
| `ask` | Explain existing code or documentation. |
| `spec` | Clarify a request and capture the proposed outcome. |
| `plan` | Break agreed work into verifiable steps. |
| `build` | Implement an approved plan one task at a time. |
| `review` | Review the local changes before opening a PR. |
| `ship` | Prepare the PR and follow its CI checks. |

## Update

### Codex

```sh
codex plugin marketplace upgrade oli-and-pi
codex plugin add oli-and-pi@oli-and-pi
```

Replace your installed Pi definition with the copy from the same release.

### Claude Code

```sh
claude plugin marketplace update oli-and-pi
claude plugin update oli-and-pi@oli-and-pi
```

Start a new session or run `/reload-plugins` to load the updated plugin.

### GitHub Copilot

In VS Code, open **Customizations ? Plugins** and select **Check for and Apply Updates**. For a CLI install, run the command below and start a fresh session.

```sh
copilot plugin update oli-and-pi
```

## License

Original Oli & Pi material uses the [MIT license](LICENSE).
