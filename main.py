import logging
import os

import discord
from discord.ext import commands
from dotenv import load_dotenv

from cogs.loader import discover_extensions
from project_paths import DATA_DIR, PROJECT_ROOT, migrate_legacy_databases


COGS_DIRECTORY = PROJECT_ROOT / "cogs"
LOGGER = logging.getLogger("nexus_bot")


class NexusBot(commands.Bot):
    def __init__(self) -> None:
        intents = discord.Intents.all()
        super().__init__(command_prefix="!", intents=intents, help_command=None)

    async def setup_hook(self) -> None:
        extensions = discover_extensions(COGS_DIRECTORY)
        if not extensions:
            raise RuntimeError(f"No cog extensions found in {COGS_DIRECTORY}")

        for extension in extensions:
            await self.load_extension(extension)
            LOGGER.info("Loaded extension: %s", extension)

        synced_commands = await self.tree.sync()
        LOGGER.info("Synced %d slash commands.", len(synced_commands))

    async def on_ready(self) -> None:
        if self.user is not None:
            LOGGER.info("Logged in as %s (%s)", self.user, self.user.id)


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    load_dotenv(PROJECT_ROOT / ".env")

    token = os.getenv("BOT_TOKEN")
    if not token:
        raise RuntimeError(
            "BOT_TOKEN is not set. Copy .env.example to .env and add your bot token."
        )

    migrate_legacy_databases(PROJECT_ROOT, DATA_DIR)
    # Existing cogs use project-relative paths for their JSON and SQLite files.
    os.chdir(PROJECT_ROOT)
    bot = NexusBot()
    bot.run(token)


if __name__ == "__main__":
    main()
