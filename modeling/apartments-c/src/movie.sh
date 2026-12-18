set -eu
for key in Door Access Detail Inside; do
  for i in 1 2 3 4 5; do
    RESUME=1 sh src/run.sh motion "$key" && break
  done
  test -f ".work/${key}23.jpg"
  ffmpeg -loglevel error -y -framerate 12 -i ".work/$key%02d.jpg" -c:v libx264 -crf 16 -pix_fmt yuv420p -movflags +faststart "previews/$key.mp4"
done
