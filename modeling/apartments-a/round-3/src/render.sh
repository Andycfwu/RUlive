#!/bin/bash
set -euo pipefail
bash src/browser.sh PlazaFront FullFront Tower LongFront Street Corner Shops Key Return East Hoja Diner Pedestrian Under Apron Clock Passage NorthPassage Reverse BShops Detail Cut Treads Single Qdoba | tee browser.txt
python src/review.py
