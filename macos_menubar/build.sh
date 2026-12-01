#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
APP_DIR="${SCRIPT_DIR}/ProDashboardBar.app"
BIN_DIR="${APP_DIR}/Contents/MacOS"

mkdir -p "${BIN_DIR}"
swiftc -O -framework Cocoa "${SCRIPT_DIR}/ProDashboardBar.swift" -o "${BIN_DIR}/ProDashboardBar"

cat > "${APP_DIR}/Contents/Info.plist" <<'PLIST'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>CFBundleExecutable</key><string>ProDashboardBar</string>
  <key>CFBundleIdentifier</key><string>io.google-pro-dashboard.menubar</string>
  <key>CFBundleName</key><string>ProDashboardBar</string>
  <key>CFBundleVersion</key><string>1.0</string>
  <key>LSUIElement</key><true/>
</dict>
</plist>
PLIST

echo "Built ${APP_DIR}"
if [[ "${1:-}" == "--launch" ]]; then
  pkill -x ProDashboardBar 2>/dev/null || true
  open "${APP_DIR}"
  echo "Launched ProDashboardBar in macOS Menu Bar."
fi
