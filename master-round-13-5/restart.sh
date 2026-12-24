#!/bin/sh
set -e
cd "$(dirname "$0")"
node build.cjs
for pid in $(lsof -nP -t -iTCP:4335 -sTCP:LISTEN | sort -u); do
 if [ "$(lsof -a -p "$pid" -d cwd -Fn | sed -n 's/^n//p')" = "$PWD" ] && ps -p "$pid" -o command= | grep -q '^node server.cjs$'; then kill "$pid"; fi
done
sleep .3
exec node server.cjs
