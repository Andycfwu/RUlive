#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
export TMPDIR="$PWD/.work"
{
 node src/audit.cjs
 node src/views.mjs Before-
 node src/views.mjs
 node src/views.mjs Trial-
} | tee browser.txt
