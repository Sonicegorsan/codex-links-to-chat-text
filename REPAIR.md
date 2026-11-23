# Repair prompt

Ask Codex with this repository open:

> Diagnose and repair Codex Links to Chat Text for my current desktop. Preserve saved link IDs and targets. Read AGENTS.md and COMPATIBILITY.md. Check `doctor`, the actual loopback CDP endpoint and its owner, main-renderer visibility, ESM module-loader export, active transcript scope and native annotation handler. Repair cdp.py, cdp.mjs, cdp_renderer.js or renderer.js as narrowly as possible. Do not modify app.asar, executable integrity checks, CSP, transcripts, the composer, global instructions or unrelated OS registrations. Do not send technical chat messages or simulate input. Use actual rendered text for quote matching, UTF-16 offsets and ambiguity checks. Run unit/contract tests and syntax checks, then test a genuine earlier message through the existing chat. Matching quote/ID plus exact highlight and visibility establishes navigation. Keyboard focus is diagnostic and may stay with the side panel; obtain separate user acceptance for the clickable URL and main-chat no-tab behavior and temporary-tab fallback disappearance. Verify the original application archive hash remains unchanged. Do not restart the desktop unless already authorized. If a supported fragment API exists, prefer it.

## Current contract

- `fragmentModules` maps the examined route scope (`Oj9r` / `tSEg`) and user-text parser (`Rfr9` / `Rr0w`). Inspect factory presence before requiring a module; missing factories must report `unsupported_adapter_module`, not webpack's opaque `undefined.call`. These aliases do not guarantee compatibility with future builds. Status must check the user parser as well as navigation exports.
- Modern Agent Plugins require the MCP schema and a bare executable name or contained relative command. On Windows the installer uses bare `powershell.exe` to invoke the selected Python/entrypoint from environment values. Test the generated cached command with real stdio requests, then verify host discovery separately. A successful direct Python call is not host tool discovery.

- A cached ESM entry exports `__webpack_require__`.
- React's existing `__codexRoot` contains live hook references to Maitai scopes. `Oj9r.GD` is the transcript route scope. Retained/inactive scopes can coexist; select the unique scope with a live controller, not merely the first matching thread.
- Existing signal-family bindings identify the controller by `revealResponseTextAnnotation`. Reading it must not replace the native registration.
- `GCrV.ut/k3`, `bhRo.A`, `m5Sp.xQ`, and `ajVv.X` resolve native targets and rendered text. They are private interfaces.
- A supported `codex://threads/<UUID>` OS handler restores the owning desktop's hidden main window. The existing React router activates the target chat. Do not start a second unrelated installation.
- A successful HTTP return may close only the CDP page target whose URL exactly matches that return link. Failed navigation leaves its diagnostic page visible.

`window_hidden`, `chat_not_mounted`, `message_not_rendered`, `quote_not_found`, `ambiguous_quote`, `navigation_unconfirmed` and `bridge_unavailable` are not success. Preserve link data independently of runtime repairs. The failed 0.2 archive candidate is historical evidence, not a fallback to install.

The main-chat click relay lives in click_handler.js and click_watcher.mjs. It must remain restricted to the main default execution context and exact own-link origin/path. Do not broaden CSP to permit browser-side localhost fetches. Its parent resolver owns stdin; when the parent exits, the watcher exits. Its heartbeat makes an abandoned click handler fail open after 15 seconds. Preserve ordinary behavior for unrelated and modified clicks.

## Version 0.4 additions

Persisted history: Dgwo.V(scope,"local").listThreadTurns with full items, ascending opaque cursors; hydrateConversationSearchMatch loads only the matched neighborhood. Rfr9.cN supplies displayed user text. User sources are UUIDs and use revealItem plus the exact data-content-search-unit-key. Never fall back to an arbitrary matching text node.

Check store identity, resolver/watcher health, source-aware runtime replacement, the global renderer navigation queue and visible retry feedback. Version 0.6.0 uses MCP connection startup and CDP disconnect shutdown, with no Task Scheduler entry. service.json stores absolute installation/profile paths and must be regenerated if moved. Do not log the control token or private URLs.

## User-controlled navigation (0.4.2)

Do not run live jumps automatically to test links. Search/create/check are non-navigating; MCP open_link is removed and rejected. All live navigation tests now require the user to click. Use check_link and non-navigating state comparisons for routine checks.

Version 0.6.0: settings load from the portable data/service.json. Both MCP and runtime must run the canonical installed module. Do not repair a cache copy in isolation. The legacy Windows task must not compete with the plugin runtime. Never run prepare_launch output without authorization to launch/restart.

## Fixed-port CDP and browser-login regression

Do not reintroduce `--remote-debugging-port=0`: Chromium can report `navigator.webdriver=true`, affecting ordinary manual browser login. Prefer an explicit free loopback port (default 9230), plus a separate `CDP-Port` file. The fixed-port launcher checks availability and writes that file; configure `CODEX_FRAGMENT_CDP_PORT_FILE` to the same path. A fixed port may leave `DevToolsActivePort` stale. Preserve a user's explicit working port and profile. `prepare_launch` only proposes changes; it never rewrites launchers or restarts the desktop. Verify the actual endpoint and bridge separately, without clicking links programmatically. See README for the bounded Cloudflare observation; do not claim this fixes every challenge loop or that a successful login proves the links module works.

## 0.7.0 startup

Read data/startup-status.json and run doctor first. The bundle Start-Codex.vbs starts the app through Launch-Codex.ps1, then waits for CDP and starts the shared resolver. Start-Runtime.vbs only attaches; it never opens or restarts Codex. MCP starts the same resolver as a fallback. The current process must actually have CDP enabled; a correctly configured shortcut is not evidence about a previously started process.

No new hooks or hook-trust exceptions are installed. SessionStart is an agent-session event, not a guaranteed desktop startup event. See https://learn.chatgpt.com/docs/hooks . Do not use hook trust bypasses to conceal deployment problems.

Keep changes in the canonical module; reinstall the host plugin after version changes. Do not edit cached copies. A current chat may need its tool catalog refreshed by the host. Do not report global availability from a successful subprocess MCP test alone.

## Bounded search continuation

search_history returns one bounded renderer batch and next_cursor. Continue with the same thread/query/role until a useful native-ID match or complete=true. total and matches_truncated describe the current batch, not all history. Do not discard partial matches or restart from the beginning. Persist the returned cursor if an external client needs to survive its own restart. Archive response_item IDs are not UI item IDs; never derive one by stripping a prefix. Use archive text to search for the actual native ID. create_link still validates a supplied ID; an absent ID does not prove the passage is absent.
