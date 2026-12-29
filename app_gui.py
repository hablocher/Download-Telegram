"""Ponto de entrada da interface gráfica Telegram → Calibre Downloader."""

from __future__ import annotations

import os
import sys

from PyQt6.QtWidgets import QApplication, QMessageBox

from src.config import ConfigRepository, DEFAULT_CONFIG_FILENAME
from src.ui.main_window import MainWindow
from src.ui.single_instance import SingleInstanceGuard
from src.ui.styles import APP_STYLESHEET


def _get_base_dir() -> str:
    """Retorna a pasta do executável (quando empacotado) ou do script."""
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.abspath(__file__))


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("Telegram → Calibre Downloader")
    app.setStyleSheet(APP_STYLESHEET)

    guard = SingleInstanceGuard(parent=app)
    if not guard.try_acquire():
        return 0

    base_dir = _get_base_dir()
    config_path = os.path.join(base_dir, DEFAULT_CONFIG_FILENAME)
    config_repo = ConfigRepository(config_path)

    try:
        window = MainWindow(config_repo)
    except Exception as exc:
        guard.release()
        QMessageBox.critical(
            None,
            "Erro ao iniciar",
            f"Não foi possível carregar '{config_path}':\n{exc}",
        )
        return 1

    guard.set_activate_callback(window._restore_from_tray)
    app.aboutToQuit.connect(guard.release)
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
