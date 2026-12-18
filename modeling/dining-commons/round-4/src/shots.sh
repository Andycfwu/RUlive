set -e
shots=club-near,club-detail,circular,beck-glass,avenue,avenue-near,bays,arcade,dining,stair,sign-evening,roof,service,bridge-nw,bridge-se,joint-lsc,joint-din,under-se,across,doors,west-pair,east-pair
node src/view.cjs hall bridge-se,bridge-nw,joint-lsc,joint-din,doors,roof >.work/hall.log
node src/view.cjs after "$shots" >.work/after.log
node src/view.cjs before "$shots" >.work/before.log
