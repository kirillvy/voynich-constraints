#!/bin/sh
# Рендер SVG в PNG для статьи/страницы: ./scripts/tools/render_svg.sh in.svg out.png [w] [h]
set -e
SVG="$1"; PNG="$2"; W="${3:-1800}"; H="${4:-1400}"
CHROME="${CHROME:-/Applications/Google Chrome.app/Contents/MacOS/Google Chrome}"
[ -f "$SVG" ] || { echo "нет $SVG"; exit 1; }
"$CHROME" --headless=new --no-sandbox --disable-gpu --disable-crashpad --disable-breakpad \
  --no-first-run --hide-scrollbars --user-data-dir="/tmp/chrome-render-$$" \
  --window-size="$W,$H" --screenshot="$PNG" "file://$(cd "$(dirname "$SVG")" && pwd)/$(basename "$SVG")" >/dev/null 2>&1
[ -s "$PNG" ] && echo "$PNG"
