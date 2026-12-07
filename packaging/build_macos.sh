#!/usr/bin/env bash
# Gera dist/AiTrendCalculator.app e dist/AiTrendCalculator-macOS.zip. Precisa rodar num Mac.
# Uso, na raiz do projeto:  bash packaging/build_macos.sh
set -euo pipefail
cd "$(dirname "$0")/.."

VERSION=$(python3 -c "import re; print(re.search(r'APP_VERSION = \"(.+?)\"', open('app.py', encoding='utf-8').read()).group(1))")

[ -d .venv ] || python3 -m venv .venv
.venv/bin/python -m pip install -q -r requirements.txt pyinstaller

# Ícone do Mac (.icns) gerado a partir do ícone do Windows.
mkdir -p build
.venv/bin/python - <<'EOF'
from PIL import Image
with Image.open("assets/app.ico") as ico:
    ico.size = max(ico.ico.sizes())
    ico.convert("RGBA").save("build/app.icns")
EOF

.venv/bin/pyinstaller --noconfirm --clean --windowed \
    --name AiTrendCalculator \
    --icon build/app.icns \
    --osx-bundle-identifier br.com.silta.AiTrendCalculator \
    --add-data "assets:assets" \
    --collect-data customtkinter \
    app.py

# Versão exibida em "Sobre" / Finder.
PLIST=dist/AiTrendCalculator.app/Contents/Info.plist
for KEY in CFBundleShortVersionString CFBundleVersion; do
    /usr/libexec/PlistBuddy -c "Set :$KEY $VERSION" "$PLIST" 2>/dev/null \
        || /usr/libexec/PlistBuddy -c "Add :$KEY string $VERSION" "$PLIST"
done

# Assinatura ad-hoc: não identifica o autor, mas é exigida para rodar em Macs com Apple Silicon.
codesign --force --deep --sign - dist/AiTrendCalculator.app

# ditto preserva a estrutura do .app (zip comum pode quebrar links simbólicos).
ditto -c -k --keepParent dist/AiTrendCalculator.app dist/AiTrendCalculator-macOS.zip
shasum -a 256 dist/AiTrendCalculator-macOS.zip
