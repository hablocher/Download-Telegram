@echo off
call conda activate dev
pip install --quiet pyinstaller
pyinstaller --noconfirm --windowed --name "TelegramCalibreDownloader" "%~dp0app_gui.py"
echo.
echo Executavel gerado em: dist\TelegramCalibreDownloader\TelegramCalibreDownloader.exe
