# Repair prompt

Ask Codex with this repository open:

> Diagnose and repair Codex Links to Chat Text for my current desktop. Preserve saved link IDs and targets. Read AGENTS.md and COMPATIBILITY.md. Check `doctor`, the actual loopback CDP endpoint and its owner, main-renderer visibility, ESM module-loader export, active transcript scope and native annotation handler. Repair cdp.py, cdp.mjs, cdp_renderer.js or renderer.js as narrowly as possible. Do not modify app.asar, executable integrity checks, CSP, transcripts, the composer, global instructions or unrelated OS registrations. Do not send technical chat messages or simulate input. Use actual rendered text for quote matching, UTF-16 offsets and ambiguity checks. Run unit/contract tests and syntax checks, then test a genuine earlier message through the existing chat. Only matching quote/ID plus focus, highlight and visibility establishes native navigation; obtain separate user acceptance for the clickable URL and main-chat no-tab behavior and temporary-tab fallback disappearance. Verify the original application archive hash remains unchanged. Do not restart the desktop unless already authorized. If a supported fragment API exists, prefer it.

## Current contract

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
