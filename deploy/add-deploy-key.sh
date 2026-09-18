#!/usr/bin/env bash
# Give the box read-only access to the private repo, from the dev machine:
#
#   bash deploy/add-deploy-key.sh          # after launch-box.sh, before bootstrap
#
# The box makes its own keypair and never sees a token; GitHub gets the public half as
# a read-only deploy key, which can clone and pull this one repo and nothing else.
# Run it again after rebuilding a box: the new box makes a new key, so drop the old one
# with `gh repo deploy-key list` / `gh repo deploy-key delete`.
#
# Paths are the box's, not this machine's — launch-box.sh fixes its user as `ubuntu`.
# The paths below are the box's and are expanded here on purpose, into the remote
# command line; that is what SC2029 warns about.
# shellcheck disable=SC2029
set -euo pipefail

REPO="WDMarais/problem-instantiation-tool"
TITLE="pit-box"
KEY="/home/ubuntu/.ssh/github"
CONFIG="/home/ubuntu/.ssh/config"
KNOWN="/home/ubuntu/.ssh/known_hosts"

echo "==> keypair on the box (kept if it already exists)"
ssh pit "test -f $KEY || ssh-keygen -t ed25519 -f $KEY -N '' -C '$TITLE' >/dev/null"

echo "==> registering the public half as a read-only deploy key"
ssh pit "cat $KEY.pub" | gh repo deploy-key add - --repo "$REPO" --title "$TITLE"

echo "==> pointing the box's git at it, and trusting github.com's host key"
ssh pit "grep -q 'Host github.com' $CONFIG 2>/dev/null \
           || printf '\nHost github.com\n    IdentityFile $KEY\n    IdentitiesOnly yes\n' >> $CONFIG
         ssh-keyscan -t ed25519 github.com >> $KNOWN 2>/dev/null
         sort -u -o $KNOWN $KNOWN"

echo "==> checking the box can reach the repo"
ssh pit "git ls-remote git@github.com:$REPO.git HEAD >/dev/null && echo '    ok'"
