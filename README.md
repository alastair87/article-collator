# article-collator
A self-hosted application for collecting, organising, searching and analysing articles from multiple information sources.

## Development

Open the repository in VS Code and run **Dev Containers: Reopen in Container**. The container provides Python 3.13, uv, Ruff, Git, the GitHub CLI and the Docker CLI with Compose.

No credentials are needed to build or start the container.

- **Docker:** `docker` inside the container uses the host's Docker daemon through `/var/run/docker.sock`, so containers it starts run on the host, and anything in the Dev Container has root-equivalent control of that daemon. Rootless Docker needs a [different socket mount](https://github.com/devcontainers/features/tree/main/src/docker-outside-of-docker#rootless-docker-support). Bind-mount paths are resolved on the host, not in the container.

- **Git:** VS Code forwards HTTPS credentials from your local Git credential helper, and SSH keys from a running SSH agent.
- **GitHub CLI:** forwarded Git credentials do not log `gh` in. Run `gh auth login` inside the container, and repeat it after a rebuild. If Git already authenticates through VS Code, answer **No** when asked to authenticate Git with your GitHub credentials.
- **Commit identity:** if `git config user.name` or `git config user.email` is empty, set it before committing.

## Miniflux

### Optional local Miniflux

Use `compose.yaml` to run Miniflux and PostgreSQL, either from the Dev
Container or from a host with Docker Compose. Create a `.env` file alongside it using `.env.example`
as a guide; choose strong database and admin passwords containing only letters,
digits, `-`, and `_`, and set the admin username. The restricted database
password characters keep the connection URL valid. Keep `.env` private: it is
ignored by Git. Do not overwrite an existing `.env` file; add the missing
variables to it instead. Compose container configuration is visible to users
with Docker access.

```bash
docker compose up -d
```

Open `http://localhost:8080` on the Docker host and sign in. The database is
stored in a named Docker volume; `docker compose down` stops the services
without deleting it. Do not use `docker compose down -v` unless you intend to
delete the database. The database password is applied when the volume is first
initialized; changing `.env` later does not change the stored password.
Changing the admin password in `.env` also does not reset an existing account;
changing the username can create another admin on startup.
Miniflux's default cleanup removes older read and unread entries; consult its
configuration documentation if you need different retention.

The port is bound to the Docker host's loopback interface, which is not the Dev
Container's `localhost`. To reach Miniflux from the Dev Container, join it to
the stack's network and use the service name:

```bash
docker network connect article-collator_default "$(hostname)"
export MINIFLUX_URL="http://miniflux:8080"
```

Repeat the `network connect` after rebuilding the container. Before
`docker compose down`, run
`docker network disconnect article-collator_default "$(hostname)"` so the
network can be removed. This local stack is optional and is not required to
start the Dev Container.

### Retrieve articles

Create an API key in Miniflux under **Settings > API Keys**, then set the
Miniflux base URL and key in the Dev Container shell. The URL may include a
base path, but must not contain credentials, a query string, or a fragment.
Use HTTPS when connecting over an untrusted network.

```bash
export MINIFLUX_URL="https://miniflux.example.org"  # local stack: http://miniflux:8080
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
