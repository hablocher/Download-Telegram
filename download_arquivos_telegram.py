"""Ponto de entrada CLI multicanal (Round-Robin com intervalo global anti-flood)."""

from __future__ import annotations

import asyncio
import os

from src.config import ConfigRepository, DEFAULT_CONFIG_FILENAME
from src.state import StateRepository
from src.telegram_service import TelegramService


async def download_telegram_files() -> None:
    config_path = os.path.join(
        os.path.dirname(os.path.abspath(__file__)), DEFAULT_CONFIG_FILENAME
    )
    config = ConfigRepository(config_path).load()
    state = StateRepository(
        state_file_path=config.state_file_path,
        ignored_log_path=config.ignored_log_file_path,
        imported_history_path=config.imported_history_file_path,
        calibre_log_path=config.calibre_log_file_path,
        default_start_message_id=config.default_start_message_id,
        database_path=config.database_file_path,
    )
    channels = state.list_channels(only_enabled=True)
    if not channels:
        print("Nenhum canal ativo encontrado no SQLite. Configure pela interface gráfica (run_gui.cmd).")
        return

    service = TelegramService(config=config)
    await service.download_channels_round_robin(channels=channels)


if __name__ == "__main__":
    asyncio.run(download_telegram_files())
