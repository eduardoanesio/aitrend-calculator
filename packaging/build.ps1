# Gera dist\AiTrendCalculator.exe (arquivo único, sem console).
# Uso, na raiz do projeto:  powershell -ExecutionPolicy Bypass -File packaging\build.ps1
$ErrorActionPreference = "Stop"
Set-Location (Split-Path $PSScriptRoot -Parent)

if (-not (Test-Path .venv)) { python -m venv .venv }
.venv\Scripts\python -m pip install -q -r requirements.txt pyinstaller

.venv\Scripts\pyinstaller --noconfirm --clean --onefile --windowed --noupx `
    --name AiTrendCalculator `
    --icon assets\app.ico `
    --version-file packaging\version_info.txt `
    --add-data "assets;assets" `
    --collect-data customtkinter `
    app.py

Get-FileHash dist\AiTrendCalculator.exe -Algorithm SHA256 | Format-List Hash, Path
