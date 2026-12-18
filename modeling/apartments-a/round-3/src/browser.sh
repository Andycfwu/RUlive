#!/bin/bash
set -eu
export CHROME="${CHROME:-$HOME/Library/Caches/ms-playwright/chromium_headless_shell-1255/chrome-headless-shell-mac-arm64/chrome-headless-shell}"
if ! test -x "$CHROME"; then unset CHROME; fi
node src/site_views.mjs "$@"
