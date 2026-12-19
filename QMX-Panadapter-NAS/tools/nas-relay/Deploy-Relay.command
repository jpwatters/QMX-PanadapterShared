#!/bin/bash
# Deploy-Relay.command — copy the updated NAS relay (TX audio) to the Synology
# over SSH, ask it to restart, and show the relay log.
#
#   NAS_HOST / NAS_USER / NAS_DIR can be overridden in the environment.
#   Needs SSH enabled on DSM (Control Panel > Terminal & SNMP) and a user that
#   can write the relay folder (an administrators-group user). Terminal will
#   ask for that user's password (twice, scp then ssh) unless an SSH key is set up.
cd "$(dirname "$0")" || exit 1
NAS_HOST="${NAS_HOST:-10.0.0.137}"
if [ -z "${NAS_USER:-}" ]; then
    read -r -p "NAS user name (an administrators-group account) [jpwatters]: " NAS_USER
    NAS_USER="${NAS_USER:-jpwatters}"
fi
NAS_DIR="${NAS_DIR:-/volume1/File Share/qmx-relay}"
SRC="$HOME/src/QMX-Panadapter-NAS/tools/nas-relay"
mkdir -p logs
LOG="logs/deploy-relay-$(date +%Y%m%d-%H%M%S).log"
{
echo "### $(date) — deploy relay to $NAS_USER@$NAS_HOST:$NAS_DIR"
for f in qmx_nas_relay.py txaudio_test.py README.md; do
    [ -f "$SRC/$f" ] || { echo "missing $SRC/$f"; exit 1; }
done
grep -q 'PROTO_TXA_OPEN' "$SRC/qmx_nas_relay.py" || { echo "qmx_nas_relay.py in $SRC has no TX audio code"; exit 1; }
echo "--- copying (enter the NAS password when asked)"
scp -o ConnectTimeout=10 "$SRC/qmx_nas_relay.py" "$SRC/txaudio_test.py" "$SRC/README.md" \
    "$NAS_USER@$NAS_HOST:\"$NAS_DIR/\"" || { echo "scp failed"; exit 1; }
echo "--- restart request + wait for the relay"
ssh -o ConnectTimeout=10 "$NAS_USER@$NAS_HOST" "cd \"$NAS_DIR\" && grep -c PROTO_TXA_OPEN qmx_nas_relay.py && touch restart.request && ls -la restart.request && echo 'restart.request created'"
cat <<'MSG'

restart.request is in place. Now in DSM: Control Panel > Task Scheduler,
select the "QMX relay check" task and click Run (check.sh sees the file,
restarts the relay with the new code and runs the network test). Then press
Return here to show the tail of qmx-relay.log.
MSG
read -r _
ssh -o ConnectTimeout=10 "$NAS_USER@$NAS_HOST" "cd \"$NAS_DIR\" && tail -25 qmx-relay.log; echo; echo '--- check.log (last 15):'; tail -15 check.log 2>/dev/null"
echo "### DONE $(date)"
} 2>&1 | tee "$LOG"
echo "Log: $LOG (this window can be closed)"
