# Codex Links to Chat Text

Let AI link directly to specific text in any local Codex chat. Version 0.6.0.

Experimental Windows desktop integration. No Computer Use, synthetic messages, model API, application-file patches or global AGENTS changes. It requires a loopback CDP endpoint and private Codex desktop interfaces; it is not an official extension API.

## Portable bundle

```text
CodexLinksToChatText/
  module/   source, plugin, skill and scripts
  data/     private links.sqlite and service.json (created during setup)
```

Extract the release outside the Codex plugin cache. Keep Python 3.10+ and Node.js 22+ installed. No third-party Python/npm dependencies are required.

From `module`, run:

```powershell
python scripts/install.py --node 'C:\path\to\node.exe' --cdp-port-file 'C:\path\to\profile\DevToolsActivePort' --codex 'C:\path\to\codex.exe'
```

The installer configures the extracted module and registers a local plugin catalog. Both the MCP facade and shared click runtime execute this same canonical module. The installed host cache is disposable; `data` is not. Paths are recorded at setup: after moving the bundle, rerun installation. A global update manager is not installed.

## Enable CDP once

The plugin cannot enable CDP inside an app that has already started without it. `prepare_launch` returns a command to review. It does not launch the app or change shortcuts. After closing Codex yourself, use `scripts/Launch-Codex.ps1 -Executable <exe>` for a regular installation, or `-Appx -PackageName <exact-name>` for the experimental Store activation route. The latter must be checked on the actual Appx build; Windows argument support does not prove Codex forwards the flags.

The script passes `--remote-debugging-address=127.0.0.1 --remote-debugging-port=0`. Configure the actual profile's `DevToolsActivePort`, not a fixed debug port. CDP permits local code execution in the app. Do not expose it to the network. Normal Start-menu launches do not automatically inherit these flags; create/pin an appropriate launcher after confirming it works. No existing shortcuts are rewritten by the plugin.

Run `python -m fragment_links doctor` to check adapter capabilities, and `python -m fragment_links prepare-launch` to prepare launch instructions. Missing CDP produces an explicit unavailable/setup-required result rather than fake links.

## Lifetime

When the host connects the local MCP, it starts/reuses one loopback resolver and its click watcher. A short-lived tool subprocess can exit without breaking saved links while Codex is open. After the configured desktop CDP endpoint disappears for 90 seconds, the resolver and watcher exit. Next plugin connection or link creation starts them again. No Windows service, scheduled task or login startup is installed.

Host connection timing matters: installing/enabling a plugin is not proof it connects immediately on every desktop launch. Until connected, old links can be unavailable. Cold-start behavior must be accepted in the intended host; call `bridge_status` if necessary. Closing only a chat does not stop the shared resolver. The obsolete scheduled-task installer has been removed.

## Tools

- `search_history(thread_id, query, role?, limit?)`: search user/assistant messages in one chat, paging persisted history without navigation. At most 30 returned matches; scan time capped at 180 seconds. It reports incomplete scans as errors, not absence.
- `create_link(target)`: save genuine thread/message IDs, an exact quote and locator. Repeated text needs an occurrence or a unique longer quote. Saved is not navigated.
- `check_link(id)`: verify a binding without opening/scanning the rendered passage.
- `bridge_status()`: inspect the existing renderer adapter without navigation.
- `prepare_launch(executable?)`: return setup status and a reviewable launch command.

Only a user's click navigates. Main-chat links are intercepted without a browser tab. Native controllers reveal the original message; exact quotes use a transient CSS Highlight. Inline preview cards for our URLs are hidden at runtime. Mouse Back / Alt+Left restore the recorded source anchor; history is in memory and lost on renderer restart. Cold-chat hydration, clipping, mouse hardware and external hosts need live acceptance. External/tldraw links use HTTP fallback; seamless no-tab behavior there is not promised.

## Persistence, update and removal

The SQLite database stores 32-hex link IDs, genuine targets, locators and a private control token, not another full transcript. Existing localhost URLs and store identity survive updates. These are local-machine links, not shareable public URLs. Do not publish private data or capability URLs.

Update by backing up `data`, replacing `module` while the owned resolver is stopped, and rerunning installation. Keep the configured resolver port (18765) to preserve old URLs. Never overwrite data from a release archive. Run `python scripts/uninstall.py --codex <codex-cli>` to remove this plugin and stop its owned resolver while always preserving `data`. Alternatively remove it through Codex and stop its owned resolver separately. The release contains no database, tokens, app archives or personal machine paths.

## Compatibility and repair

The adapter was developed against desktop build 26.1106.51428 and depends on private React/module interfaces. Future updates can break it. See COMPATIBILITY.md and REPAIR.md. There is no automatic repair guarantee or standing maintenance commitment. Historical ASAR patch code has been removed from this release.

```powershell
python -m unittest discover -s tests -v
node --test tests/bridge.test.cjs
python scripts/package.py <output.zip>
```

Offline contract tests are not evidence of live navigation. MIT licensed; not affiliated with OpenAI.
