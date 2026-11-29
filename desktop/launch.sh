#!/usr/bin/env bash
# Safe launcher for the JARVIS desktop shell on Linux.
#
# Prefers the system-linked binary from a .deb install (most reliable with
# Mesa), then the locally built binary, then the AppImage. If WebKit still
# fails on EGL/DRI, retries once with software rendering.
set -uo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Snap terminals export LIBGL_DRIVERS_PATH pointing at their own Mesa drivers.
# The system EGL loader cannot use those (DRI_Mesa ABI mismatch), so drop them.
if [ -z "${JARVIS_KEEP_ENV:-}" ]; then
  for key in LIBGL_DRIVERS_PATH LIBVA_DRIVERS_PATH; do
    case "${!key:-}" in
      *"/snap/"*) unset "$key" ;;
    esac
  done
fi

# Bypass WebKitGTK's surfaceless-EGL probe (an additional EGL failure path).
export WEBKIT_DISABLE_DMABUF_RENDERER="${WEBKIT_DISABLE_DMABUF_RENDERER:-1}"

pick_binary() {
  if command -v jarvis-desktop >/dev/null 2>&1; then
    command -v jarvis-desktop
    return
  fi
  if [ -x "$HERE/src-tauri/target/release/jarvis-desktop" ]; then
    printf '%s\n' "$HERE/src-tauri/target/release/jarvis-desktop"
    return
  fi
  local image
  for image in "$HERE"/src-tauri/target/release/bundle/appimage/*.AppImage; do
    if [ -x "$image" ]; then
      printf '%s\n' "$image"
      return
    fi
  done
  return 1
}

BIN="$(pick_binary)" || {
  echo "JARVIS desktop binary not found. Run: cd '$HERE' && npm run tauri build" >&2
  exit 127
}

echo "Starting JARVIS desktop: $BIN" >&2
LOG="$(mktemp)"
trap 'rm -f "$LOG"' EXIT

"$BIN" 2>&1 | tee "$LOG"
STATUS=${PIPESTATUS[0]}

if [ "$STATUS" -ne 0 ] && grep -Eqi 'EGL|DRI_Mesa|GLX' "$LOG"; then
  echo "Graphics initialisation failed; retrying with software rendering." >&2
  export LIBGL_ALWAYS_SOFTWARE=1
  exec "$BIN"
fi

exit "$STATUS"
