#!/bin/bash
# send_awareness.sh - run on Kali. Sends ONE awareness e-mail to ONE lab mailbox.
set -e
SERVER=172.16.0.12
TO=alice@lab.test
BODY=$(mktemp)
trap 'rm -f "$BODY"' EXIT
cat > "$BODY" <<'M'
Hello Alice,

Please review the updated remote access rules before the end of the day:

http://web.lab.test/awareness/

IT Support

---
LAB EXERCISE SIM-TEST-001 - sent inside an isolated student lab.
M
swaks --server "$SERVER" --port 25 \
  --helo kali.lab.test \
  --from it-support@lab.test --to "$TO" \
  --header "Subject: Action needed: updated remote access rules" \
  --header "X-Lab-Test: SIM-TEST-001" \
  --body "@$BODY"
