#!/usr/bin/env bash
# Copies the data files that observatory_mcp.py and ask_ai.py read into connector/data/, then checks the
# connector against that copy. The Tests and Publish site workflows both run it, and Publish site
# deploys the copy with the function (README.md, "How it's hosted").
set -euo pipefail
cd "$(dirname "$0")/.."
rm -rf connector/data && mkdir connector/data
cp site/data/{registry,catalog_index,municipalities,exposure_municipio}.json site/data/*_series.json site/data/dictionary_*.json connector/data/
node connector/ask_catalog.js > connector/data/ask_catalog.txt   # what the model step of Ask chooses from (docs/ask-ai.md)
node connector/map_data.js > connector/data/map_data.json         # what show_map draws, shaded by the site's own engine
pip install --quiet -r connector/requirements.txt
OBSERVATORY_DATA=connector/data python connector/test_observatory_mcp.py
python connector/test_ask_ai.py
