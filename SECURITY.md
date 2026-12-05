# Security

## Reporting a vulnerability

Please report it privately: open the repository's **Security** tab and choose
**Report a vulnerability**. Do not open a public issue.

Include what you found, how to reproduce it and what an attacker could do with
it. You should hear back within a week.

## What matters most here

- One end user reading or changing another user's memories.
- Leaking LLM keys.
- Anything that lets a web page or outside party run code on the server.

## Running it safely

- Remember has no authentication. Anyone who can reach the server has full
  access, so keep it on your own machine or a private network, or put your own
  access control in front of it. Open access by itself is not a vulnerability.
- Set `CORS_ORIGINS` to your real frontend origin instead of `*`.
- Plugins listed in `REMEMBER_PLUGINS` run with the server's privileges; install
  only ones you trust.
