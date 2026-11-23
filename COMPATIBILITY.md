# Compatibility and live evidence

## Local repair, 2026-11-22 (not a published release)

An independent chat followed the retrieval skill but could not create a link. The current renderer lacked two previously hardcoded module IDs; explicit aliases restore the route scope and user-message parser, with checked exports and fail-closed errors. Non-navigating search completed across 299 history pages and located an old user message. Creation through the generated MCP launcher succeeded; actual clicking remains a separate user acceptance check.

The host also rejected the modern manifest's absolute Python command. The installer now generates a bare executable command while preserving the selected interpreter and canonical data location. Host-wide tool availability after reinstallation is not established by the subprocess test. No desktop restart, application-file patch, synthetic message or automated navigation was used.

Examined desktop: Windows portable build 26.1106.51428, Owl/Chrome 157, 2026-11-14.

- Original `app.asar` SHA-256: `54b74a9131680fc9eead711ed5d9f718f6127c22222ca60d2e3b577a707e2485`.
- The 0.2 ASAR patch passed syntax/per-member integrity checks but **failed startup**: Electron FATAL `Integrity check failed for asar archive`. The original was restored and its hash verified. Do not reinstall that candidate.
- 0.3 connects to the existing CDP port and imports the already cached ESM entry's `__webpack_require__`. No application files are changed.
- A genuine older assistant message was searched through native IPC. CDP invoked the original annotation handler. Its acknowledgement matched the requested quote and ID; focus, highlight and visibility were all true.
- A localhost return URL returned HTTP 200 after that native navigation. The user confirmed: the site opened and returned to the original fragment.
- Closing the exact already-open return-page target through CDP was checked; that target disappeared from discovery. The user confirmed automatic closure after a new click, then confirmed the runtime click handler performed the same jump without opening a tab.
- The native virtualization waits for animation frames while the main window is hidden. The module now restores it with the registered thread URI, then retries. This was exercised on the live desktop.
- Web/mobile ChatGPT and remote-host chats are not validated.

No private chat IDs or quotes are distributed in this repository. Private interfaces remain update-sensitive; this report does not establish compatibility with other builds.

The main-chat click relay was accepted visually by the user. This acceptance does not establish no-tab behavior in tldraw or an external browser. The registered link URL remains valid for the HTTP fallback. The resolver and watcher are running locally; OS autostart and installation into every chat are not claimed.

## 0.4 live checks, 2026-11-14

- Persisted-history search reached the terminal cursor across 19 pages in the test chat, including old user requests. Search no longer depends on currently rendered/loaded history.
- Native navigation confirmed exact quote, focus, highlight and visible range for two old user messages (including the first message), and a saved assistant link from 0.3.
- Windows current-user logon task installed and started through Task Scheduler. Authenticated resolver stop was followed by automatic worker restart, same store identity and successful navigation using the saved user link.
- Full Windows sign-out/reboot and a full Codex process restart were not performed during this update. Watcher reconnection and service recovery are tested separately; do not describe them as a witnessed OS reboot.

## 0.4.3

Exact Range highlighting replaces the block pulse for both roles. Contract tests cover sentence boundaries, UTF-16, repeated matches, replacement and expiration. No live navigation is performed automatically; visual acceptance of the existing URL is left to the user.

## 0.4.4

Runtime filter matched two own-link inline cards and set their display to none in the live main renderer. Contract fixtures verify ordinary websites, query URLs, files and sidebar cards remain visible; reused rows and disposal restore previous inline display. No navigation was invoked.

## 0.4.6 cold-chat readiness

A single user click now retries temporary hydration-placement and message-not-rendered results, up to six attempts with backoff and a 12-second retry budget. It stops if the user switches chats; missing quotes are not retried. Synthetic regression tests reproduce a first hydration failure followed by delayed render and success. Actual cold-chat first-click acceptance remains a user test; no unsolicited navigation is performed.

## 0.5.0 source history

Synthetic tests verify bounded capture, destination-only back interception, duplicate mouse phase suppression, and viewport-offset restoration. Mouse Back and Alt+Left are wired only in the main renderer. No actual back/forward navigation or input simulation is used during installation; live mouse acceptance is pending.

## 0.5.1 long user prompts

Do not center the parent pre-wrap div of a user quote: it may contain the whole prompt and be inside an overflow-hidden collapsed viewport. The adapter now aligns the actual quote rect through clipping ancestors, waits for layout passes, and checks visibility against clipping viewports, not only the window. A synthetic regression covers inner hidden scrolling plus the outer transcript viewport. No automatic live jump is performed.

## 0.6.0 packaging and lifecycle

MCP connection startup and CDP-disconnect shutdown have a local synthetic endpoint integration test. This does not prove the desktop connects MCP at app launch. Appx flag forwarding, full desktop restart, cold target click and physical mouse Back need separate acceptance. Earlier live click acceptance applies to 0.5.x, not automatically to this release.

## 0.6.0 installed acceptance (2026-11-16)

- 22 Python tests and 18 JavaScript contract tests passed locally.
- MCP launched using the installed cache manifest: version 0.6.0, all five tools exposed; bridge connected and click relay active.
- Migration preserved all saved link IDs/targets, database identity and locator records (private migration report is not distributed).
- User confirmed the existing old-chat link, highlight and mouse Back worked after replacing the runtime. No synthetic message or automated navigation was used.
- Original application archive hash remained unchanged.
- Full desktop/OS restart and Store/Appx launch-helper forwarding were not exercised. MCP connection timing at desktop startup remains a documented limit.

## Local fixed-port follow-up (2026-11-18; not a new release)

The previous port-0 default was found to affect ordinary embedded-browser login: the Cloudflare diagnostic reported automated-browser detection and `navigator.webdriver=true`. After changing the app launchers to fixed loopback CDP 9223 and fully restarting, the user reported login worked. A separate check observed a loopback listener and responding `/json/version`. No network routing, cookies, browser-property spoofing or Browser Use permission was changed. This does not prove a universal Cloudflare cause; `webdriver` was not remeasured after the restart. A fixed-port discovery file replaced `DevToolsActivePort` in the local configuration. Desktop launch/login acceptance is separate from MCP activation, click navigation and Appx-helper forwarding.

Follow-up verification on the same date: 28 Python tests and 18 JavaScript tests passed. The fixed loopback CDP endpoint responded and non-navigating doctor reported a connected main-renderer adapter. However, the local link resolver was unavailable and the inline click relay inactive after the user restart. This leaves MCP/runtime activation after desktop restart unresolved; working CDP and successful manual login do not establish working saved-link clicks. No link was opened during verification, no application was restarted, and the working launch/configuration files were not changed by this documentation/source follow-up. New release publication remains pending.

## 0.7.2 notification race

A user reported a failure toast despite an apparently successful jump or Back. Inspection confirmed the previous link timer and URL-only result matching could outlive a newer Back or retry. Synthetic tests now cover these orderings. This identifies a possible cause, not proof of the exact reported live sequence. Inline replies carry an operation ID and a bounded status code; genuine failures remain visible. User click/Back acceptance is pending.
