# Codex Links to Chat Text

Let AI link directly to specific text in local Codex chats.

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
python scripts/install.py --node 'C:\path\to\node.exe' --cdp-port-file 'C:\path\to\profile\CDP-Port' --codex 'C:\path\to\codex.exe'
```

The installer configures the extracted module and registers a local plugin catalog. Both the MCP facade and shared click runtime execute this same canonical module. The installed host cache is disposable; `data` is not. Paths are recorded at setup: after moving the bundle, rerun installation. A global update manager is not installed.

## Enable CDP once

The plugin cannot enable CDP inside an app that has already started without it. `prepare_launch` returns a command to review. It does not launch the app or change shortcuts. After closing Codex yourself, use `scripts/Launch-Codex.ps1 -Executable <exe>` for a regular installation, or `-Appx -PackageName <exact-name>` for the experimental Store activation route. The latter must be checked on the actual Appx build; Windows argument support does not prove Codex forwards the flags.

The launcher defaults to `--remote-debugging-address=127.0.0.1 --remote-debugging-port=9230`. Use `-CdpPort <1..65535>` to choose another fixed port. It refuses an occupied loopback port and writes the chosen value to a separate `CDP-Port` file (`-CdpPortFile`, or `<UserDataPath>/CDP-Port`). Configure `CODEX_FRAGMENT_CDP_PORT_FILE` to that exact file. The launcher only checks availability before starting; verify the actual listening endpoint after launch. Do not overwrite Chromium's own `DevToolsActivePort`: a fixed-port launch need not refresh it and a stale value can break the bridge.

Port **9230 is a project convention**, chosen slightly away from 9222/9223, not a reservation or a guarantee of fewer conflicts. The [IANA registry](https://www.iana.org/assignments/service-names-port-numbers/service-names-port-numbers.csv) currently lists 9223РІР‚вЂњ9254 as Unassigned, but applications can still use it: [Elasticsearch HTTP](https://www.elastic.co/docs/solutions/elasticsearch-solution-project/search-connection-details) can select a port in 9200РІР‚вЂњ9300. Keep the availability check and choose another explicit port if needed. An existing configured port (including 9223) is preserved; changing the default does not migrate a running instance or its discovery file.

For example, after closing Codex yourself:

```powershell
& ./scripts/Launch-Codex.ps1 -Executable 'C:\path\to\ChatGPT.exe' -UserDataPath 'C:\path\to\profile' -CdpPort 9230
python scripts/install.py --node 'C:\path\to\node.exe' --cdp-port-file 'C:\path\to\profile\CDP-Port' --codex 'C:\path\to\codex.exe'
```

`prepare_launch` preserves a configured fixed port/discovery file in its proposed command. If the old configuration uses `DevToolsActivePort`, it proposes `CDP-Port` and reports that configuration must be updated; it does not change the live setup. Explicit configuration always takes priority. Otherwise discovery prefers an existing profile `CDP-Port`, with legacy `DevToolsActivePort` as a read-only compatibility fallback.

CDP permits local code execution in the app. Bind only to loopback. Normal Start-menu launches do not inherit these flags automatically; pin an appropriate launcher after confirming it works. No existing shortcuts are rewritten by the plugin.

### Manual login repeats a Cloudflare challenge

Avoid `--remote-debugging-port=0` for this integration. Chromium can set `navigator.webdriver=true` specifically for port 0, even while a person is using the embedded browser normally ([MDN](https://developer.mozilla.org/en-US/docs/Web/API/Navigator/webdriver)). This can affect site automation checks. On one Windows desktop, Cloudflare's diagnostic reported that signal and login repeated a challenge; after changing the whole-app launch flag to a fixed loopback port and the user fully restarting the app, the user confirmed login worked again. This is an observed association, not proof that every Cloudflare loop has this cause; the browser property was not remeasured after that restart.

Check the app's actual launch arguments, confirm the selected port is free before launch, and verify `http://127.0.0.1:<port>/json/version` after an authorized launch. Keep the discovery file and `CODEX_FRAGMENT_CDP_PORT_FILE` consistent. If another program owns the port, choose another explicit port and update the matching file/configuration instead of attaching to it. App launch CDP is separate from the in-app Browser Use / full-CDP permission. This change does not spoof `webdriver`, bypass challenges or move cookies; it removes an unwanted side effect of the debug launch setting.

Run `python -m fragment_links doctor` to check CDP, resolver identity and inline relay separately, and `python -m fragment_links prepare-launch` to prepare launch instructions. Missing CDP produces an explicit unavailable/setup-required result rather than fake links.

## Lifetime

The generated Start-Codex.vbs launches the configured desktop and starts/reuses one loopback resolver and its click watcher. Start-Runtime.vbs can be called by an existing trusted desktop launcher. MCP connection is a fallback, not the cold-start guarantee. A short-lived tool subprocess can exit without breaking saved links while Codex is open. After the configured desktop CDP endpoint disappears for 90 seconds, the resolver and watcher exit. Next plugin connection or link creation starts them again. No Windows service, scheduled task or login startup is installed.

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

## Source map

- `fragment_links/core.py`: immutable link identities, SQLite storage and paged history search.
- `fragment_links/server.py`: MCP tool definitions, retrieval instructions and loopback resolver.
- `fragment_links/startup.py`, `lifecycle.py`: readiness checks, startup and owned process lifetime.
- `fragment_links/cdp.py`, `cdp.mjs`, `cdp_renderer.js`: private desktop adapter. Keep host-version changes here.
- `fragment_links/click_handler.js`, `click_watcher.mjs`: user-click relay and reconnection.
- `scripts/install.py`, `uninstall.py`: canonical installation and preserved data.
- `scripts/package.py`: reproducible ZIP, portable manifests, local documentation-link validation and checksum.

The public source repository, installed bundle and development backups have different roles. The installed runtime must use one canonical module; backups are not fallback execution paths. Keep build experiments and acceptance evidence outside the release archive.
