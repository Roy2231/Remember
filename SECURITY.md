# Security

## Reporting a vulnerability

Please report it privately: open the repository's **Security** tab and choose
**Report a vulnerability**. Do not open a public issue.

Include what you found, how to reproduce it and what an attacker could do with
it. You should hear back within a week.

## What matters most here

- One account reading or changing another account's workspace, through the
  dashboard or with an API key.
- One end user reading or changing another user's memories.
- Getting past GitHub sign-in when it is switched on, or signing in as someone
  outside `GITHUB_ALLOWED_USERS`.
- Leaking LLM keys, API keys or sign-in tokens.
- Anything that lets a web page or outside party run code on the server.

## Running it safely

- Without sign-in, anyone who can reach the server has full access. Before
  exposing a server, set `GITHUB_CLIENT_ID`, `GITHUB_CLIENT_SECRET` and
  `GITHUB_ALLOWED_USERS` (see the README). An open server with sign-in switched
  off is not a vulnerability.
- `GITHUB_ALLOWED_USERS` decides who may sign in. Left empty, anyone with a
  GitHub account can, and each gets a private workspace. Set it if the server is
  only for you or your team.
- Set `SECRET_KEY` to a long random value and keep it private. Accounts' own
  model keys are encrypted with it. Anyone who has both it and the database file
  can read those keys.
- On a server open to everyone, set `SHARED_MODEL_DAILY_LIMIT` so one account
  cannot use up the server's own model key.
- Set `CORS_ORIGINS` to your real frontend origin instead of `*`.
- Plugins listed in `REMEMBER_PLUGINS` run with the server's privileges; install
  only ones you trust.
