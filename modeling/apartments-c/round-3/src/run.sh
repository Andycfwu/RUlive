set -eu
mkdir -p .work
export NODE_PATH=$PWD/../../../phase-3a/node_modules
"$NODE_PATH"/.bin/esbuild src/review.js --bundle --outfile=.work/render.js
node src/check.mjs "$@"
