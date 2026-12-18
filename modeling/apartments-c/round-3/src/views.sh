set -eu
for side in block final; do
 for attempt in 1 2 3 4; do
  if RESUME=1 sh src/run.sh "$side"; then break; fi
  if [ "$attempt" = 4 ]; then exit 1; fi
 done
done
