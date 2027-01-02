# article-collator
A self-hosted application for collecting, organising, searching and analysing articles from multiple information sources.

## Development

Open the repository in VS Code and run **Dev Containers: Reopen in Container**. The container provides Python 3.13, uv, Ruff, Git and the GitHub CLI.

No credentials are needed to build or start the container.

- **Git:** VS Code forwards HTTPS credentials from your local Git credential helper, and SSH keys from a running SSH agent.
- **GitHub CLI:** forwarded Git credentials do not log `gh` in. Run `gh auth login` inside the container, and repeat it after a rebuild. If Git already authenticates through VS Code, answer **No** when asked to authenticate Git with your GitHub credentials.
- **Commit identity:** if `git config user.name` or `git config user.email` is empty, set it before committing.

## Miniflux

Create an API key in Miniflux under **Settings > API Keys**, then set the
Miniflux base URL and key in the Dev Container shell. The URL may include a
base path, but must not contain credentials, a query string, or a fragment.
Use HTTPS when connecting over an untrusted network.

```bash
export MINIFLUX_URL="https://miniflux.example.org"
read -rs -p "Miniflux API key: " MINIFLUX_API_KEY; echo
export MINIFLUX_API_KEY
uv run python -m article_collator
```

The command displays up to 20 articles ordered by publication date, newest
first, including read and unread entries. Each includes its title, feed title
(publisher), publication date, and URL. If no entries exist, it says so.
Keep the API key private; do not commit it or put it in shell history.

Run the checks with:

```bash
uv run python -m unittest discover -s tests
ruff check .
ruff format --check .
```
