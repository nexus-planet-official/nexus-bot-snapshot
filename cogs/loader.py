from pathlib import Path


def discover_extensions(cogs_directory: Path) -> list[str]:
    """Return import paths for Python cog modules in deterministic order."""
    if not cogs_directory.is_dir():
        raise FileNotFoundError(f"Cog directory does not exist: {cogs_directory}")

    return [
        f"cogs.{path.stem}"
        for path in sorted(cogs_directory.glob("*.py"))
        if path.name not in {"__init__.py", "loader.py"}
    ]
