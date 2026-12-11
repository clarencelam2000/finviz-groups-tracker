#!/usr/bin/env bash
# Installs the Chrome that the chrome-devtools MCP server (.mcp.json) drives,
# and, in a cloud session, the plain (non-root) user it runs as.
#
# Runs as a SessionStart hook (.claude/settings.json) and again from the
# launcher (.claude/hooks/chrome-devtools-mcp.sh) if a session somehow starts
# the server before the hook ran. Idempotent: a repeat run is ~0.05 s.
#
# Cloud only: it does nothing unless CLAUDE_CODE_REMOTE=true (or FORCE=1), so
# it never installs anything on your own computer.
#
# Why a plain user: cloud sessions run as root, and Chrome refuses to start as
# root with its sandbox on (crbug.com/638180). We keep Chrome's sandbox ON and
# run Chrome (and the MCP server that launches it) as CHROME_USER instead. The
# cloud kernel allows unprivileged user namespaces, which is what Chrome's
# sandbox needs for a non-root user. (Owner decision 2026-12-08: "Try non-admin
# first"; do NOT add --no-sandbox. See SPRINT § DEVTOOLS-ROOT.)
#
# What it installs: Chrome for Testing (Google's official automation build of
# Chrome), version CHROME_VERSION, via Google's @puppeteer/browsers tool, into
# INSTALL_DIR, with a stable symlink INSTALL_DIR/current-chrome to the binary.
# INSTALL_DIR is outside /root because /root is not readable by CHROME_USER.
#
# Why Chrome for Testing and not the Google Chrome .deb: the cloud egress proxy
# blocks dl.google.com (the .deb host) but allows storage.googleapis.com (the
# Chrome for Testing host). chrome-devtools-mcp officially supports both.
# Why an explicit version and not "stable": resolving the "stable" alias needs
# googlechromelabs.github.io, which the cloud proxy also blocks.
#
# CHROME_VERSION: keep it equal to the Chrome that chrome-devtools-mcp's bundled
#   Puppeteer pins (chrome-devtools-mcp 1.15.0 ships puppeteer 26.0.0, which pins
#   158.0.8127.91). When you bump chrome-devtools-mcp in .mcp.json, bump this too:
#   `npm pack puppeteer-core@<version>` and grep its lib for `chrome: '`.
# BROWSERS_TOOL_VERSION: pinned @puppeteer/browsers release used to download.
# CHROME_USER / CHROME_USER_HOME: the plain user Chrome runs as (cloud, root only).
# Never fails the session: every error path exits 0 with a message on stderr.
set -uo pipefail

CHROME_VERSION="${CHROME_VERSION:-158.0.8127.91}"
BROWSERS_TOOL_VERSION="3.3.1"
CHROME_USER="chromedev"
CHROME_USER_HOME="/var/lib/chrome-devtools-mcp"
if [[ "$(id -u)" == "0" ]]; then
  INSTALL_DIR="/opt/chrome-devtools-mcp"
else
  INSTALL_DIR="${HOME}/.cache/chrome-devtools-mcp-browser"
fi
LINK="${INSTALL_DIR}/current-chrome"

if [[ "${CLAUDE_CODE_REMOTE:-}" != "true" && "${FORCE:-}" != "1" ]]; then
  exit 0
fi

warn() { echo "chrome-devtools: $*" >&2; }

# 1. Chrome for Testing.
if ! { [[ -x "${LINK}" ]] && "${LINK}" --version 2>/dev/null | grep -q "${CHROME_VERSION}"; }; then
  mkdir -p "${INSTALL_DIR}"
  # The tool prints "chrome@<version> <absolute path to the binary>".
  out="$(npx -y "@puppeteer/browsers@${BROWSERS_TOOL_VERSION}" install "chrome@${CHROME_VERSION}" \
    --path "${INSTALL_DIR}" 2>&1 | tail -1)"
  bin="${out#* }"
  if [[ ! -x "${bin}" ]]; then
    warn "Chrome install failed: ${out}"
    exit 0
  fi
  # Linux only: install missing shared libraries if the image lacks them.
  if [[ "$(uname -s)" == "Linux" ]] && ldd "${bin}" 2>/dev/null | grep -q "not found"; then
    npx -y "@puppeteer/browsers@${BROWSERS_TOOL_VERSION}" install "chrome@${CHROME_VERSION}" \
      --path "${INSTALL_DIR}" --install-deps >/dev/null 2>&1 || warn "some Chrome system libraries are missing"
  fi
  ln -sfn "${bin}" "${LINK}"
  chmod -R a+rX "${INSTALL_DIR}"
  echo "chrome-devtools: $("${LINK}" --version)"
fi

# 2. Plain user for Chrome (only when we are root, i.e. the cloud container).
# NOTE (DEVTOOLS-RACE, 2026-12-11): the SessionStart hook and the MCP launcher can
# run this script at the same moment. Two parallel useradd calls left the home dir
# owned by a different uid than the final user, so the launcher's mkdir failed and
# the MCP server died ("Connection closed"). flock serialises the user creation.
if [[ "$(id -u)" == "0" ]]; then exec 9>/run/chrome-devtools-install.lock; flock -w 120 9 || true; fi
if [[ "$(id -u)" == "0" ]] && ! id "${CHROME_USER}" >/dev/null 2>&1; then
  useradd --system --create-home --home-dir "${CHROME_USER_HOME}" \
    --shell /usr/sbin/nologin "${CHROME_USER}" || { warn "could not create ${CHROME_USER}"; exit 0; }
fi
exit 0
