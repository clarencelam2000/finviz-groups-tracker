#!/usr/bin/env bash
# Installs the Chrome that the chrome-devtools MCP server (.mcp.json) drives.
#
# Runs as a SessionStart hook (.claude/settings.json). It only installs in a
# Claude Code cloud session (CLAUDE_CODE_REMOTE=true), because the cloud image
# has Node but no Chrome. On your own computer it does nothing; run it by hand
# with FORCE=1 if you ever want the same pinned Chrome locally.
#
# What it installs: Chrome for Testing (Google's official automation build of
# Chrome), version CHROME_VERSION, via Google's @puppeteer/browsers tool, into
# INSTALL_DIR. It then points a stable symlink (INSTALL_DIR/current-chrome) at the
# binary so .mcp.json can use one fixed --executablePath on any platform.
#
# Why Chrome for Testing and not the Google Chrome .deb: the cloud egress proxy
# blocks dl.google.com (the .deb host) but allows storage.googleapis.com (the
# Chrome for Testing host). chrome-devtools-mcp officially supports both.
#
# Why an explicit version and not "stable": resolving the "stable" alias needs
# googlechromelabs.github.io, which the cloud proxy also blocks.
#
# CHROME_VERSION: keep it equal to the Chrome that chrome-devtools-mcp's bundled
#   Puppeteer pins (chrome-devtools-mcp 1.15.0 ships puppeteer 26.0.0, which pins
#   158.0.8127.91). When you bump chrome-devtools-mcp in .mcp.json, bump this too:
#   `npm pack puppeteer-core@<version>` and grep its lib for `chrome: '`.
# BROWSERS_TOOL_VERSION: pinned @puppeteer/browsers release used to download.
# Idempotent: a second run with the same version is a no-op (~0.1 s).
set -euo pipefail

CHROME_VERSION="${CHROME_VERSION:-158.0.8127.91}"
BROWSERS_TOOL_VERSION="3.3.1"
INSTALL_DIR="${HOME}/.cache/chrome-devtools-mcp-browser"
LINK="${INSTALL_DIR}/current-chrome"

if [[ "${CLAUDE_CODE_REMOTE:-}" != "true" && "${FORCE:-}" != "1" ]]; then
  exit 0
fi

if [[ -x "${LINK}" ]] && "${LINK}" --version 2>/dev/null | grep -q "${CHROME_VERSION}"; then
  exit 0
fi

mkdir -p "${INSTALL_DIR}"
# The tool prints "chrome@<version> <absolute path to the binary>".
out="$(npx -y "@puppeteer/browsers@${BROWSERS_TOOL_VERSION}" install "chrome@${CHROME_VERSION}" \
  --path "${INSTALL_DIR}" 2>&1 | tail -1)"
bin="${out#* }"
if [[ ! -x "${bin}" ]]; then
  echo "chrome-devtools: Chrome install failed: ${out}" >&2
  exit 0  # never block the session over this
fi

# Linux only: install missing shared libraries if the image lacks them.
if [[ "$(uname -s)" == "Linux" ]] && ldd "${bin}" 2>/dev/null | grep -q "not found"; then
  npx -y "@puppeteer/browsers@${BROWSERS_TOOL_VERSION}" install "chrome@${CHROME_VERSION}" \
    --path "${INSTALL_DIR}" --install-deps >/dev/null 2>&1 || \
    echo "chrome-devtools: some Chrome system libraries are missing" >&2
fi

ln -sfn "${bin}" "${LINK}"
echo "chrome-devtools: $("${LINK}" --version)"
