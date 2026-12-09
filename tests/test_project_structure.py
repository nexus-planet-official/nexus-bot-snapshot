import tempfile
import unittest
from pathlib import Path

from cogs.loader import discover_extensions
from project_paths import migrate_legacy_databases


class DiscoverExtensionsTests(unittest.TestCase):
    def test_discovers_python_cogs_in_sorted_order(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            cogs_directory = Path(temporary_directory)
            (cogs_directory / "zebra.py").touch()
            (cogs_directory / "alpha.py").touch()
            (cogs_directory / "__init__.py").touch()
            (cogs_directory / "notes.txt").touch()

            self.assertEqual(
                discover_extensions(cogs_directory),
                ["cogs.alpha", "cogs.zebra"],
            )

    def test_missing_cog_directory_fails_explicitly(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            missing_directory = Path(temporary_directory) / "missing-cogs"

            with self.assertRaises(FileNotFoundError):
                discover_extensions(missing_directory)

    def test_project_discovery_excludes_loader_helper(self) -> None:
        project_root = Path(__file__).resolve().parents[1]
        extensions = discover_extensions(project_root / "cogs")

        self.assertIn("cogs.security", extensions)
        self.assertNotIn("cogs.loader", extensions)
        self.assertNotIn("cogs.__init__", extensions)


class LegacyDatabaseMigrationTests(unittest.TestCase):
    def test_moves_legacy_database_and_sqlite_sidecars(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            project_root = Path(temporary_directory)
            data_directory = project_root / "data"
            (project_root / "users.db").write_bytes(b"database")
            Path(f"{project_root / 'users.db'}-wal").write_bytes(b"wal")

            migrate_legacy_databases(project_root, data_directory)

            self.assertEqual((data_directory / "users.db").read_bytes(), b"database")
            self.assertEqual(
                Path(f"{data_directory / 'users.db'}-wal").read_bytes(), b"wal"
            )
            self.assertFalse((project_root / "users.db").exists())

    def test_refuses_to_overwrite_a_database_in_data_directory(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            project_root = Path(temporary_directory)
            data_directory = project_root / "data"
            data_directory.mkdir()
            (project_root / "users.db").write_bytes(b"old")
            (data_directory / "users.db").write_bytes(b"current")

            with self.assertRaises(FileExistsError):
                migrate_legacy_databases(project_root, data_directory)

            self.assertEqual((project_root / "users.db").read_bytes(), b"old")
            self.assertEqual((data_directory / "users.db").read_bytes(), b"current")


if __name__ == "__main__":
    unittest.main()
