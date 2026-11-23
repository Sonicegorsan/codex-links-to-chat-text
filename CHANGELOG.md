## 0.7.11

- Add the same passage-link icon to the GitHub README, plugin listing and composer. The release ZIP includes the icon.

## 0.7.10 (local candidate)

- Queue an early Back press while an inline link with a saved source is opening, then restore it once it is available.
- Show a neutral notice when the exact quote was highlighted and final visibility could not be confirmed.

## 0.7.9 (local candidate)

- Resolve the active transcript from its visible scroll container so retained hidden chats cannot disable Back or supply the wrong source viewport.

## 0.7.8 (local candidate)

- Keep the Back position after an exact highlight when final visibility is unconfirmed. Offer an explicit return button in the retry notice when a source position is available.

## 0.7.7 (local candidate)

- Give native scrolling a short settling window before reporting that an exact highlighted quote is offscreen.

## 0.7.6 (local candidate)

- Restore the clicked link's viewport position directly when it is still mounted. Remember the visible source chat and scroll position for successful jumps from a browser or side panel.
- Associate the Back entry with the actual successful link request.

## 0.7.5 (local candidate)

- Confirm a visible exact highlight even when the side panel retains keyboard focus. The fallback page reports which visual check failed.

## 0.7.4 (local candidate)

- Prompt agents to cite earlier decisions and requirements when those sources matter to the answer, even if the user did not request links. Reuse verified links to the same passage.

## 0.7.3 (local candidate)

- Consume the complete Back mouse gesture even when a fast same-chat return finishes before button release. Later phases of that press must not escape into native tab history; the next ordinary Back remains available.
- Regression verified with synthetic events; live mouse acceptance remains separate.

## 0.7.2 (local candidate)

- Correlate click and Back replies by operation ID. Starting Back cancels the previous link notification timer; late replies cannot overwrite a newer action or confirmed success.
- Preserve resolver outcome codes in inline feedback instead of reporting every failure as a disconnected module. No automatic navigation is used for verification.

## 0.7.1 (local candidate)

- Resume history searches with bounded batches and opaque cursors instead of losing progress at a full-scan timeout.
- Keep partial matches and distinguish batch counts from whole-history coverage.
- Explain archive/native ID differences; obtain link targets from native search results.
- Accept the examined current renderer module IDs and generate a host-compatible modern MCP command/cwd.

# 0.7.0 (local candidate)

- Desktop bundle launcher starts the shared resolver before any agent turn; MCP remains a fallback.
- Portable generated launchers stay beside module/ and data/; move/reinstall preserves stored link IDs.
- Doctor reports CDP, resolver identity and active inline relay separately.
- English skill, tool descriptions and MCP instructions actively trigger history retrieval and source links.
- Installer/removal preserve private data; startup replaces one bounded diagnostic file.
- Preserve fixed-port setup improvements and the user's existing configured port.
- Cold desktop launch and independent-chat agent use remain explicit live acceptance gates.

# Unreleased local follow-up

- Use 9230 as the suggested installation default; preserve explicit configured ports and the historical 9223 login-fix observation.

- Replace the port-0 launcher default with explicit loopback 9230; reject zero/occupied ports and use a separate CDP-Port file.
- Preserve fixed-port discovery in prepare_launch; prefer CDP-Port in automatic profile discovery.
- Document the observed manual-login/Cloudflare side effect and the limits of that evidence.
- Keep working configuration intact; no new release or external comment published.

# 0.6.0

- Rename to Codex Links to Chat Text; preserve internal binding identity and saved URLs.
- Portable module/data layout and canonical MCP/runtime entry.
- Load persistent CDP configuration automatically in MCP processes.
- Start the shared resolver on MCP connection; retire it after desktop CDP disconnect grace.
- Add read-only prepare_launch tool and explicit portable/Appx launch helper.
- Remove obsolete ASAR patch implementation and its diagnostic-only tests.
- No scheduled task installed by the bundle setup.

Live app restart, Appx forwarding, cold navigation and mouse hardware acceptance remain separate checks.
