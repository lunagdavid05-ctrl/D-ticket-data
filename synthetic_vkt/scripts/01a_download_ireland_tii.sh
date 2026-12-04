#!/bin/bash
# Ireland: TII per-site daily counts by vehicle class (data.tii.ie, CC BY 4.0).
# Sample: days 8-21 of every month, 2015-2025 (14 days = each weekday twice), to keep the download small.
# Works inside the output folder so paths with spaces are never passed through xargs.
cd "$(dirname "$0")/../data/raw/ie_tii" || exit 1
for y in $(seq 2015 2025); do for m in $(seq -w 1 12); do for d in $(seq -w 8 21); do
  f="per-site-class-aggr-$y-$m-$d.csv"; [ -s "$f" ] && continue
  echo "https://data.tii.ie/Datasets/TrafficCountData/$y/$m/$d/$f"
done; done; done | xargs -P 4 -n 1 sh -c 'curl -s -f --retry 3 -o "$(basename "$0")" "$0" || echo "FAILED $0"'
echo "DONE: $(ls | wc -l) files"
