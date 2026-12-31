#!/bin/bash
# Starts the browsers of this project's Playwright beside a worker of hopper, which can't start one itself. `test_environment` in
# hopper.json names this file. It runs in a copy of main, behind walls: nothing here can reach the internet or the owner's files.
#
# Before the first run, install the browsers in a folder that hopper.json names in `tools`:
#   PLAYWRIGHT_BROWSERS_PATH=~/.ai-pegboard/browsers npx playwright install chromium
# Then put the full path of that folder here. HOME isn't the owner's here, so ~ doesn't work.
export PLAYWRIGHT_BROWSERS_PATH="/Users/you/.ai-pegboard/browsers"
# Without this, Chromium writes a download to a folder that is closed, and each download is canceled.
export MAC_CHROMIUM_TMPDIR="$TMPDIR"

# It listens on this computer only. Without --host, the whole local network could use it.
node_modules/.bin/playwright run-server --host 127.0.0.1 --port "$PORT" > "$TMPDIR/said" 2>&1 &
server=$!
until /usr/bin/grep -q "Listening on" "$TMPDIR/said"; do
    if ! kill -0 $server 2> /dev/null; then
        /bin/cat "$TMPDIR/said" >&2
        exit 1
    fi
    /bin/sleep 0.1
done

# Playwright's own tests read this variable, so nothing in them has to change.
echo "PW_TEST_CONNECT_WS_ENDPOINT=ws://127.0.0.1:$PORT/"
echo ready
wait $server
