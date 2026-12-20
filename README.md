# Oli & Pi

Hi! I’m Victor and I currently work as a software engineer on the [Nio](https://www.hp.com/us-en/industrial-digital-presses/hp-nio-ai-powered-companion.html) team at HP. I’ve been observing how the way we work with agents has evolved. They’re more self-sufficient and autonomous, and they can try many different approaches to solve the same thing. In hindsight, there have been times when I gave an agent a task and only realized later that I already had a particular way I wanted it to go. That’s why I’ve been interested in how people work in this “agentic” era, using workflows, deterministic steps, hooks, and code to give agents a path to follow. Prose guidance can still be ignored or interpreted differently by the agent, even when it seemed clear to me when I wrote it.

And that’s why I’m sharing Oli & Pi, it’s a coding agent workflow that takes you from the first question to a pull request.

Bring a bug report, a rough feature idea, or a piece of code you’re trying to understand. Oli helps you work out what needs to happen and checks in when there’s a decision to make. Pi does the dirty work. It digs into the code, carries out the task, and reports back with what it found, what changed, and how it checked the result.

You can ask a quick question or take a change all the way through planning, building, review, and shipping. The bundle includes 23 skills that help keep changes focused, code readable, and tests tied to the behavior you care about.

Oli & Pi draws inspiration from Stripe’s blueprint for building software with agents, Addy Osmani’s development workflow, and some skills from Lauren Tan's pstack. However, I've adapted the workflow to try and minimize token usage as it doesn't invoke by itself any type of loops, swarms, exhaustive reviews nor different paths for the same task.

Another aspect I took into account is that Oli checks in with the developer so it makes it a back and forth interaction but it can also be instructed to carry a task on it's own.

## Requirements

Start with the coding assistant you already use. Oli & Pi works with:

- Codex,
- Claude Code,
- and GitHub Copilot.

Set up the client you plan to use, then follow its install steps below.

For Copilot, you can use the Copilot harness in VS Code or the Copilot CLI.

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

In VS Code, select the **Copilot** harness in Chat or the Agents window.

- Open **Customizations**,
- then use **Browse → Configure Marketplaces** to add `victor-capriles/oli-and-pi`.
- Find `oli-and-pi` in that marketplace and install it.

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

In VS Code, open **Customizations → Plugins** and select **Check for and Apply Updates**. For a CLI install, run the command below and start a fresh session.

```sh
copilot plugin update oli-and-pi
```

## Contributing

If you find a bug or have an idea for Oli & Pi, open an issue or pull request and tell us what you were trying to do.

### Branches

Start from `main` and name the branch after the change, such as `fix/clarify-pi-setup` or `docs/install-notes`.

### Commits

Use [Conventional Commits](https://www.conventionalcommits.org/en/v1.0.0/) with a short, imperative subject, like: `fix: clarify Pi setup`.

Use:

- `feat:` for features,
- `fix:` for fixes,
- `docs:` for documentation, and
- `chore:` for maintenance.

### Pull requests

Keep each PR focused on one change. Describe what changed, why it matters, and how you checked it.

- For skill changes, include a sample prompt and what happened.
- For installation changes, list the clients you tested.
- When usage changes, update the README.

PRs need to meet these standards before they can be merged.

## Make it your own

Clone Oli & Pi to experiment locally or fork it to keep your own version on GitHub. Add skills for the work you do often, rewrite a workflow step to fit your projects, or use Oli & Pi as the starting point for your own plugin.

## License

Original Oli & Pi material uses the [MIT license](LICENSE).

---

**Disclaimer:** Oli & Pi is a personal project. The views and opinions expressed here are my own and do not represent those of my employer.
