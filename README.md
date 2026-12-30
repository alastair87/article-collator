# article-collator
A self-hosted application for collecting, organising, searching and analysing articles from multiple information sources.

## Development

Open the repository in VS Code and run **Dev Containers: Reopen in Container**. The container provides Python 3.13, uv, Ruff, Git and the GitHub CLI.

No credentials are needed to build or start the container.

- **Git:** VS Code forwards HTTPS credentials from your local Git credential helper, and SSH keys from a running SSH agent.
- **GitHub CLI:** forwarded Git credentials do not log `gh` in. Run `gh auth login` inside the container, and repeat it after a rebuild. If Git already authenticates through VS Code, answer **No** when asked to authenticate Git with your GitHub credentials.
- **Commit identity:** if `git config user.name` or `git config user.email` is empty, set it before committing.
