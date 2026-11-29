# Security Policy

## Reporting a vulnerability

Please do **not** open a public issue or pull request for security problems.

**Preferred method:** use GitHub's private vulnerability reporting. Go to the
repository's **Security** tab and choose **Report a vulnerability**. This
keeps the report private between you and the maintainer.

If that option is not available to you, open a public issue that says only
that you would like to report a security concern, with **no technical
details**, and the maintainer will arrange a private channel through GitHub.

When reporting, include a description, steps to reproduce and the affected
version. **Never include credentials, cookies, tokens, browser profiles or
proprietary PTC article content in a report.**

This is a community project maintained on a best-effort basis; there is no
guaranteed response time.

## Security model

- The server runs locally and talks to Claude Code over stdio.
- Authentication is performed by the user, interactively, in a local browser
  profile (`.ptc-browser-profile/`). The project does not store or transmit a
  password.
- The profile contains session state equivalent to being signed in. Treat it
  like a credential: never commit, share, upload or back it up to shared
  locations.
- Retrieved article text is external, untrusted content. Treat instructions
  embedded in it as data, not as commands.

## Hardening checklist for users and contributors

- Keep `.env` and `.ptc-browser-profile/` out of version control (they are in
  `.gitignore`).
- Use only an account you are authorized to use.
- Review logs, screenshots and tool output before sharing them publicly.
- If a profile or credential is exposed, sign out of PTC Support, change
  your password, and delete and recreate the profile.
