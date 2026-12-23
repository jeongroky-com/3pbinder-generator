#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

if [ ! -d ".venv" ]; then
  python3 -m venv .venv
  .venv/bin/pip install --upgrade pip
  .venv/bin/pip install -r requirements.txt
fi

export PYINSTALLER_CONFIG_DIR="$(pwd)/.pyinstaller_cache"
.venv/bin/pyinstaller --clean --noconfirm 3p_generator.spec
echo ""
echo "✓ macOS 앱 빌드 완료: $(pwd)/dist/3P바인더_PDF생성기.app"
