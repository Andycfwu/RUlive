set -eu
sh src/run.sh motion
ffmpeg -loglevel error -y -framerate 12 -i .work/Turn%02d.jpg -frames:v 48 -c:v libx264 -crf 17 -pix_fmt yuv420p -movflags +faststart previews/Walk.mp4
