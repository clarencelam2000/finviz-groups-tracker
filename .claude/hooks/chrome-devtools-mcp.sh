#!/usr/bin/env bash
# Launcher for the chrome-devtools MCP server (.mcp.json). Usage:
#   chrome-devtools-mcp.sh <npm package@version> [server flags...]
# .mcp.json passes the pinned package and every server flag, so they stay
# visible there; this script only decides WHO runs it and WHICH Chrome.
#
# As root (cloud sessions): Chrome won't start as root with its sandbox on, so
# the server and the Chrome it launches run as the plain user CHROME_USER, with
# Chrome's sandbox left ON (owner decision 2026-12-08, SPRINT § DEVTOOLS-ROOT).
# Before dropping to that user it refreshes, from the root-only /root/.ccr,
# the cloud proxy's CA so the plain user can reach the web through the proxy:
#   - a world-readable copy of the CA bundle for Node (NODE_EXTRA_CA_CERTS)
#   - the proxy CA in CHROME_USER's own Chrome certificate store (NSS)
# It runs the installer first if the SessionStart hook hasn't (idempotent).
#
# Not root (your own computer): runs the server as you, with the pinned Chrome
# for Testing if you installed it (FORCE=1 install-chrome-for-devtools.sh),
# otherwise the server's default (your installed Chrome stable).
#
# stdout is the MCP channel: nothing here may print to stdout.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CHROME_USER="chromedev"
CHROME_USER_HOME="/var/lib/chrome-devtools-mcp"
ROOT_INSTALL_DIR="/opt/chrome-devtools-mcp"
PROXY_CA="/root/.ccr/agent-proxy-ca.crt"
PROXY_CA_BUNDLE="/root/.ccr/ca-bundle.crt"

export CHROME_DEVTOOLS_MCP_NO_USAGE_STATISTICS=1
export CHROME_DEVTOOLS_MCP_NO_UPDATE_CHECKS=1

if [[ "$(id -u)" != "0" ]]; then
  local_chrome="${HOME}/.cache/chrome-devtools-mcp-browser/current-chrome"
  if [[ -x "${local_chrome}" ]]; then
    exec npx -y "$@" --executablePath="${local_chrome}"
  fi
  exec npx -y "$@"
fi

# Root: make sure Chrome and the plain user exist.
if [[ ! -x "${ROOT_INSTALL_DIR}/current-chrome" ]] || ! id "${CHROME_USER}" >/dev/null 2>&1; then
  CLAUDE_CODE_REMOTE=true "${HERE}/install-chrome-for-devtools.sh" >&2 || true
fi

# Repair the home dir owner if it doesn't match the user (DEVTOOLS-RACE: a past
# parallel useradd left it owned by another uid; every as_user step then fails).
if id "${CHROME_USER}" >/dev/null 2>&1; then
  mkdir -p "${CHROME_USER_HOME}"
  if [[ "$(stat -c %u "${CHROME_USER_HOME}")" != "$(id -u "${CHROME_USER}")" ]]; then
    chown -R "${CHROME_USER}:$(id -g "${CHROME_USER}")" "${CHROME_USER_HOME}"
  fi
fi

as_user() { setpriv --reuid="${CHROME_USER}" --regid="${CHROME_USER}" --init-groups \
  env HOME="${CHROME_USER_HOME}" "$@"; }

if [[ -r "${PROXY_CA_BUNDLE}" ]]; then
  install -m 0644 "${PROXY_CA_BUNDLE}" "${ROOT_INSTALL_DIR}/ca-bundle.crt"
  export NODE_EXTRA_CA_CERTS="${ROOT_INSTALL_DIR}/ca-bundle.crt"
  export SSL_CERT_FILE="${ROOT_INSTALL_DIR}/ca-bundle.crt"
fi
if [[ -r "${PROXY_CA}" ]] && command -v certutil >/dev/null 2>&1; then
  install -m 0644 "${PROXY_CA}" "${ROOT_INSTALL_DIR}/agent-proxy-ca.crt"
  nss="sql:${CHROME_USER_HOME}/.pki/nssdb"
  as_user mkdir -p "${CHROME_USER_HOME}/.pki/nssdb"
  [[ -f "${CHROME_USER_HOME}/.pki/nssdb/cert9.db" ]] || \
    as_user certutil -d "${nss}" -N --empty-password >&2
  # Replace, not add: the proxy CA can change between containers.
  as_user certutil -d "${nss}" -D -n agent-proxy >/dev/null 2>&1 || true
  as_user certutil -d "${nss}" -A -n agent-proxy -t "C,," \
    -i "${ROOT_INSTALL_DIR}/agent-proxy-ca.crt" >&2
fi

cd "${CHROME_USER_HOME}"
exec setpriv --reuid="${CHROME_USER}" --regid="${CHROME_USER}" --init-groups \
  env HOME="${CHROME_USER_HOME}" npx -y "$@" --executablePath="${ROOT_INSTALL_DIR}/current-chrome"
