# Security Policy

## Reporting a vulnerability

Do not post credentials, exploit details, or a working attack in a public
issue. Contact the maintainers privately through the contact method listed on
the project's GitHub profile. Include the affected component, impact, and
reproduction details that can be shared safely.

## Protecting deployments

- Keep `.env`, bot tokens, and API credentials out of Git and public logs.
- Use the deployment platform's secret manager for credentials.
- Revoke and replace an exposed token immediately; removing it from a commit
  does not make it safe again.
- Grant the bot only the Discord permissions it needs.
- Never put backend secrets in browser JavaScript.
- The dashboard in this snapshot has no backend. Do not expose control
  endpoints until server-side authentication and authorization are implemented.
- Keep dependencies and the bot runtime updated.

## Snapshot scope

This repository is an older snapshot and does not describe the security posture
of the currently operated bot. Its security-related cogs are not a guarantee
against abuse or attacks. Review, test, and configure this code independently
before deployment.

The full documentation index is in [docs/](docs/).
