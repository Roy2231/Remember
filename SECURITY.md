# Security

## Reporting a vulnerability

Please report it privately: open the repository's **Security** tab and choose
**Report a vulnerability**. Do not open a public issue.

Include what you found, how to reproduce it and what an attacker could do with
it. You should hear back within a week.

## What matters most here

- One end user reading or changing another user's memories.
- Reaching dashboard or playground endpoints without signing in.
- Account takeover (login, password reset, API keys).
- Leaking API keys, reset tokens or LLM keys.

## Running it safely

- Set a long random `JWT_SECRET` and a strong `ADMIN_PASSWORD`.
- Never set `DEV_RETURN_RESET_TOKEN` outside local development.
- Set `CORS_ORIGINS` to your real frontend origin instead of `*`.
- Plugins listed in `REMEMBER_PLUGINS` run with the server's privileges; install
  only ones you trust.
