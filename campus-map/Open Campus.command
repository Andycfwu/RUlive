#!/bin/zsh
cd "${0:A:h}"
export PATH="/usr/local/bin:/opt/homebrew/bin:$PATH"
url=http://127.0.0.1:4177
if curl -fsS "$url/versions" 2>/dev/null | grep -q '"revision"'; then
 open "$url"
else
 node tools/build.cjs || exit 1
 (sleep 1 && open "$url") &
 exec node server.cjs
fi
