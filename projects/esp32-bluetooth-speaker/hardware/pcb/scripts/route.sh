#!/bin/sh
# Autoroute route/bt-speaker.dsn with Freerouting 2.6 CLI (FREEROUTING=path to the binary).
set -eu
cd "$(dirname "$0")/../route"
rm -f bt-speaker.ses
"${FREEROUTING:-freerouting-cli}" -de bt-speaker.dsn -do bt-speaker.ses \
    --router.autorouter.max_passes="${PASSES:-80}" --router.max_threads=1 \
    --router.optimizer.enabled=false --router.autorouter.via_in_pad=false \
    --usage_and_diagnostic_data.disable_analytics=true > fr.log 2>&1
grep -E 'unrouted' fr.log | tail -1
