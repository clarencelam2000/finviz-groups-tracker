## 2026-12-08 — Chrome DevTools MCP for coding sessions (DEVTOOLS-MCP)

**Status:** PR open for owner merge; safe to close. Blocked on one owner call (DEVTOOLS-ROOT).

**Why:** owner said "Add it" to adding the official Chrome DevTools MCP server so cloud sessions can debug the live PWA in a real Chrome.

**Landed (PR):** `.mcp.json` (`chrome-devtools-mcp@1.15.0`, `--headless --isolated --no-usage-statistics --no-performance-crux`, `--executablePath` = hook's symlink, no-stats + no-update-check env vars); `.claude/settings.json` (`enabledMcpjsonServers: ["chrome-devtools"]` + SessionStart hook); `.claude/hooks/install-chrome-for-devtools.sh` (cloud only, idempotent, ~5 s first run, ~0.02 s after); README § Chrome DevTools, CLAUDE.md section, SPRINT rows DEVTOOLS-MCP / DEVTOOLS-ROOT.

**Verified in a cloud session:** the hook installs Chrome for Testing 158.0.8127.91 (no missing libraries); the server starts over stdio with the exact `.mcp.json` args, reports v1.15.0, confirms usage statistics off, and lists 33 tools. `claude mcp list` sees the server (shows "pending approval" in that non-interactive listing).

**Not working yet:** every browser tool fails with "Chrome does not start as root" (cloud sessions run as root). The usual fix is `--chrome-arg=--no-sandbox`; not added because it turns off Chrome's own sandbox, so it's the owner's call (DEVTOOLS-ROOT). The live-app console test is still to do after that.

**Not verified:** that a fresh web session auto-loads `.mcp.json` and runs the hook (only checkable by starting one after merge). Google Chrome proper can't be installed here: the cloud proxy blocks dl.google.com and googlechromelabs.github.io.

**Update same day (DEVTOOLS-ROOT, owner chose "Try non-admin first"):** added `.claude/hooks/chrome-devtools-mcp.sh` as the `.mcp.json` command. As root it creates/uses plain user `chromedev` (hook does `useradd --system`), installs Chrome to `/opt/chrome-devtools-mcp/` (root's home isn't readable by that user), copies the proxy CA bundle there for Node and into the user's NSS store for Chrome, then `setpriv`s to the user. Sandbox verified on: renderer has `Seccomp: 2`, `NoNewPrivs: 1`, its own pid/user namespaces; no `--no-sandbox` anywhere. From a clean container (no Chrome, no user) the first server start self-installs (~8 s) and works.

**Console test:** the cloud network refuses `clarencelam2000.github.io` (HTTP 403 from the egress proxy, root too), so the live URL can't load in a cloud session. Served `docs/` from the default branch on `127.0.0.1:8765`: page loaded, live data from raw.githubusercontent.com returned 200 (proves the proxy CA works for the plain user), console showed 2 load failures = `cdn.tailwindcss.com` and `cdnjs.cloudflare.com` (also blocked by the network), a 404 for `/favicon.ico` (local server root, not the app) and one deprecation warning (`apple-mobile-web-app-capable`). Without PapaParse the tabs show "No data available". Tracked as DEVTOOLS-NET.
