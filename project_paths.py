from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent
DATA_DIR = PROJECT_ROOT / "data"
ASSETS_DIR = PROJECT_ROOT / "assets"


def migrate_legacy_databases(project_root: Path, data_directory: Path) -> None:
    """Move pre-reorganization SQLite files into data without overwriting data."""
    data_directory.mkdir(parents=True, exist_ok=True)

    for database_name in ("users.db", "security_logs.db"):
        legacy_database = project_root / database_name
        if not legacy_database.exists():
            continue

        legacy_files = [
            legacy_database,
            Path(f"{legacy_database}-wal"),
            Path(f"{legacy_database}-shm"),
        ]
        existing_files = [path for path in legacy_files if path.exists()]
        conflicts = [
            data_directory / path.name
            for path in existing_files
            if (data_directory / path.name).exists()
        ]
        if conflicts:
            conflict_list = ", ".join(str(path) for path in conflicts)
            raise FileExistsError(
                f"Cannot migrate {legacy_database}; destination already exists: "
                f"{conflict_list}"
            )

        for source in existing_files:
            source.replace(data_directory / source.name)
