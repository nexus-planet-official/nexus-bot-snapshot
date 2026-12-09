# Nexus Planet — Discord Bot Snapshot

> **Historical snapshot:** This repository is an older snapshot, roughly a year
> old, of the bot's code. It is not the complete or current production bot.
> The bot currently in operation has continued to evolve and is substantially
> more advanced than the version published here. Security features and behavior
> described below refer only to this snapshot; do not treat them as a guarantee
> about the live bot or as a current security assessment.

**العربية:** [دليل المشروع بالعربية](README.ar.md)  
**Feature diagrams:** [docs/FEATURES.md](docs/FEATURES.md) ·
[Architecture](docs/ARCHITECTURE.md) · [Architecture diagram](docs/architecture.svg)  
**Policies:** [Security](SECURITY.md) · [Code of Conduct](docs/CODE_OF_CONDUCT.md)

## What is in this snapshot?

The project is a Python Discord bot organized as extensions (cogs). The
included source covers server moderation and utilities, economy and leveling,
suggestions and tickets, voice features, and interactive games. The feature
guide distinguishes code that is present in this repository from broader
product descriptions.

## Repository map

```text
.
├── assets/           Images used by bot features
├── cogs/             Discord command and event extensions
├── dashboard/        Static control-panel prototype (no backend included)
├── data/             JSON configuration and persistent bot data
├── docs/             English/Arabic guides, policies, and SVG diagrams
├── tests/            Automated tests
├── main.py           Bot entry point
├── project_paths.py  Shared project, asset, and data paths
├── requirements.txt  Python dependencies
└── .nixpacks/        Deployment-platform configuration
```

## Run locally

Requirements: Python 3.10+, a Discord bot application, and FFmpeg on `PATH` for
voice/music features. Enable the privileged Discord intents required by the
extensions in the Developer Portal.

1. Create and activate a virtual environment.
2. Install dependencies: `python -m pip install -r requirements.txt`.
3. Copy `.env.example` to `.env`; set `BOT_TOKEN` and any optional IDs or
   integration credentials needed by the features you use.
4. Run `python main.py`.

The entry point resolves project paths independently of the shell's working
directory. Feature data and SQLite databases live in `data/`.

## Tests

```sh
python -m unittest discover -s tests -v
```

## Important notes

- Never commit `.env`, bot tokens, API keys, or local database files.
- The `dashboard/` directory contains only a static frontend. Its controller
  backend is not part of this repository, so its actions do not work until a
  properly authenticated backend is supplied.
- Review [docs/SECURITY.md](docs/SECURITY.md) before deploying.
- This project is distributed under [GPL-3.0](LICENSE.txt).

## Project links

- Website: https://bot.nexus-planet.com/
- Source repository: https://github.com/ahmad-9d/disocrd-bot-system
- Support community: https://discord.gg/BbX5ZpVAxp
