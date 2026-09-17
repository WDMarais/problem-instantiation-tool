#!/usr/bin/env bash
# The one shell step on the box: install what box.py needs, then hand over to it.
# Run once, as ubuntu, from the cloned repo with deploy/box.env in place:
#
#   bash ~/problem-instantiation-tool/deploy/bootstrap.sh
#
# It stays shell because it runs before uv exists. Everything that decides anything is
# in box.py, which is stdlib-only and so runs under the system python3.
set -euo pipefail

# The versions the site is known-good against on the dev machine (2026-09-17).
UV_VERSION="0.11.11"
DENO_VERSION="2.9.5"

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo "==> packages"
sudo apt-get update -qq
# gettext-base is not used by box.py (it renders the templates itself); certbot's nginx
# package is not needed either, since certonly --webroot writes no nginx config.
sudo apt-get install -y nginx certbot git curl unzip

echo "==> uv $UV_VERSION"
curl -LsSf "https://astral.sh/uv/$UV_VERSION/install.sh" \
  | sudo env UV_INSTALL_DIR=/usr/local/bin INSTALLER_NO_MODIFY_PATH=1 sh

echo "==> Deno $DENO_VERSION (renders the KaTeX on every page)"
curl -fsSL https://deno.land/install.sh \
  | sudo env DENO_INSTALL=/usr/local sh -s -- "v$DENO_VERSION" --no-modify-path

echo "==> handing over to box.py"
exec python3 "$HERE/box.py" setup
