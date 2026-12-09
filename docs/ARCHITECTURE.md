# Repository architecture

```text
main.py ──> cogs/loader.py ──> cogs/*.py
                                  │
                 ┌────────────────┴───────────────┐
                 v                                v
          data/*.json, *.db                assets/*.{png,gif}
```

- `main.py`: validates startup configuration, loads extensions once through
  `setup_hook`, and syncs slash commands.
- `cogs/`: Discord command and event extensions. `loader.py` is a helper, not a
  Discord extension.
- `project_paths.py`: absolute paths for project data and image assets.
- `data/`: persistent JSON files and SQLite databases.
- `assets/`: images used by welcome and profile cards.
- `dashboard/`: standalone static frontend prototype; no controller backend is
  included.
- `docs/`: feature documentation, SVG diagrams, policies, and translations.
- `.nixpacks/`: deployment configuration expected by the hosting platform.

The JSON and image files were moved from the repository root without changing
their names. At startup, a legacy `users.db` or `security_logs.db` in the
repository root is moved to `data/`, including SQLite sidecar files. Startup
stops with an explicit error rather than overwriting a database if both
locations already contain the same database.

Arabic guide: [ARCHITECTURE.ar.md](ARCHITECTURE.ar.md).
