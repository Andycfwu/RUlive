#!/bin/zsh
cd "${0:A:h}"
export PATH="/usr/local/bin:/opt/homebrew/bin:$PATH"
url=http://127.0.0.1:4335/
function previewReady(){
 curl -fsSI --max-time 2 "$url" 2>/dev/null | grep -qi 'X-RuLive-Build'
}
if ! previewReady; then
 node server.cjs &
 pid=$!
 for try in {1..30};do
  sleep .2
  if previewReady;then break;fi
 done
fi
if ! previewReady;then echo "RuLive could not start. Check port 4335.";exit 1;fi
open "$url"
sleep .5
ip="$(ipconfig getifaddr en0)"
if [[ -n "$ip" && -f phone.url && -f phone.png && "$(cat phone.url)" == "http://$ip:4335/join/"* ]];then
 open phone.png
else
 echo "The Mac preview is ready. Connect to Wi-Fi and restart the preview for a new phone code."
fi
if [[ -n "$pid" ]]; then wait "$pid"; fi
