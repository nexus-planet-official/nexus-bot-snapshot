# Features in this repository snapshot

> This is a historical snapshot, not the current production bot. The operating
> bot has evolved significantly beyond the code published here. These diagrams
> explain the repository's visible feature groups; they are illustrative and
> do not promise complete functionality, safety, or parity with the live bot.

Arabic guide: [FEATURES.ar.md](FEATURES.ar.md).

## Moderation and security

The snapshot contains moderation/security cogs for warnings, filtering,
permission checks, and additional security-related event handling. The
actual configuration and behavior depend on Discord permissions and
environment settings. No diagram is a guarantee against raids or destructive
actions.

![Illustrative moderation and security workflow](security.svg)

## Economy and leveling

The economy cog uses a SQLite user store and a JSON shop definition for
balances and shop interactions. The leveling and activity cogs track
participation and use the shared user database.

![Illustrative economy and leveling workflow](economy-leveling.svg)

## Community tools

The snapshot includes suggestion and ticket extensions, plus join/leave
events. Channel and role settings are supplied through environment variables.

![Illustrative community support workflow](community.svg)

## Voice

Voice and voice-security extensions provide the repository's voice-related
commands and controls. Voice operation requires the correct Discord
permissions, dependencies, and FFmpeg where applicable.

![Illustrative voice workflow](voice.svg)

## Games and entertainment

Interactive game extensions include Tic-Tac-Toe, Rock-Paper-Scissors, and a
quiz-style game. The snapshot also includes entertainment and music-related
extensions; their external-service requirements can vary.

![Illustrative games workflow](games.svg)

## Automation and bot events

Other cogs cover automatic replies, announcements, role tools, logging,
giveaways, and member events. Features that require IDs or credentials must be
configured in `.env`.

## Cog index

| Cog | What it contains in this snapshot |
|---|---|
| `activity.py` | Weekly activity tracking and rewards |
| `advanced_security.py` | Manual warnings and violation records |
| `ai.py` | Gemini-backed ask and chat reset commands |
| `announce.py` | Interactive announcement creation |
| `auto_responses.py`, `dm_handler.py` | Automatic message responses |
| `bot.py`, `dev.py`, `help.py`, `info.py`, `ping.py` | Status, developer sync, help, server/user info, and latency |
| `economy.py`, `leveling.py`, `profile.py` | Balances, shop, XP, rankings, and profile cards |
| `events.py`, `logging.py` | Member events and server event logging |
| `fun.py`, `millionaire.py`, `rps.py`, `tictactoe.py` | Entertainment and interactive games |
| `giveaway.py` | Giveaways and rerolls |
| `interactive_embed.py` | Interactive embed creation |
| `massdm.py`, `send.py` | Staff-oriented direct-message tools |
| `music.py`, `voice.py`, `voice_security.py` | Music playback and voice controls/security |
| `reaction_roles.py`, `role_manager.py`, `role_notifier.py` | Role assignment and role notifications |
| `security.py` | Warnings, bad-word filtering, and moderation utilities |
| `suggestion.py`, `tickets.py` | Suggestion review and support tickets |

## How extensions are loaded

`main.py` creates the bot, then `cogs/loader.py` discovers Python extension
modules in a stable order during startup. Persistent JSON and SQLite files are
stored in `data/`; reusable image files are in `assets/`.

See [ARCHITECTURE.md](ARCHITECTURE.md) for the project layout and
[SECURITY.md](SECURITY.md) for deployment guidance.
