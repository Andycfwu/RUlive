set -eu
for key in Street Front Detail Portal Access CourtC LawnC CourtWest Greenway Entry Door Inside Reverse; do
  cp "first/previews/$key.png" "previews/$key-before.png"
done
mkdir -p .work/stills
for i in 1 2 3 4 5; do
  RESUME=1 STILLS=.work/stills sh src/run.sh final Detail Door Access CourtC LawnC Street Front Portal CourtWest Greenway Entry Inside Reverse && break
done
for key in Street Front Detail Portal Access CourtC LawnC CourtWest Greenway Entry Door Inside Reverse; do
  cp ".work/stills/$key.png" "previews/$key.png"
done
