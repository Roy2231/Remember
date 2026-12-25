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

## What is built in

- Each account's data is kept apart by workspace, enforced in one place for
  every read and write (`backend/workspace.py`).
- Sign-in tokens are random, stored only as hashes, and expire. A sign-in must
  finish in the same browser that started it.
- API keys for Remember are stored only as hashes. A key is shown once, when it
  is made; a lost key is replaced, not recovered. Keys saved by an older
  version are hashed the first time the server starts.
- Accounts' own model keys are encrypted before they are stored and are never
  sent back to the browser. They can only be used with a fixed list of model
  services, so the server cannot be pointed at other addresses.
- Every response carries headers that stop the site being framed and stop
  scripts from anywhere but the site itself. API replies are never cached.
- Requests over 1 MB are refused. With sign-in on there are limits on requests
  a minute and on how much one account can store (see the README).
- Anyone can erase their own workspace.

## Known limits

- Rate limits are counted in memory by one server process and start again when
  it restarts.
- Sign-in tokens live in the browser's local storage.
- Memory text is passed to the language model as written. Do not treat a
  model's reply as trusted instructions.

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
