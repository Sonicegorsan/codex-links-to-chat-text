<p align="center">
  <img src="assets/chat-links.png" width="96" height="96" alt="">
</p>

# Codex Links to Chat Text

A Windows Codex plugin written by Codex that lets the assistant find earlier discussions and link to the exact text.

Ask **“Where did we decide that?”** Get a link to the original message, click to reveal and highlight the passage, then use Back to return. Works with your messages and assistant replies across local chats.

## Install

Requires Windows, Python 3.10+, Node.js 22+ and Codex desktop with its CLI. No pip/npm packages are needed; Python and Node are not bundled.

Download the plugin ZIP from [GitHub Releases](https://github.com/Sonicegorsan/codex-links-to-chat-text/releases) and extract it into a permanent folder outside the plugin cache. Use your existing desktop executable and profile:

```powershell
python module/scripts/install.py --node 'C:/tools/node.exe' --cdp-port-file 'C:/CodexProfile/CDP-Port' --codex 'C:/tools/codex.exe' --app-exe 'C:/Codex/ChatGPT.exe' --user-data 'C:/CodexProfile'
```

Close Codex yourself, then open the generated **Start-Codex.vbs**. Use that launcher for future starts: it enables local CDP and starts the link handler before your first prompt. Enable the plugin in Codex.

Your folder contains `module/`, persistent `data/`, and the launchers. Keep `data/` when updating. [Setup, updates and removal](docs/SETUP.md).

## Limits

- Experimental: depends on CDP and private desktop interfaces that can change after updates. No application-file patches or Computer Use.
- Links work on the computer holding their saved data; they are not public sharing URLs.
- Search and link creation never move your screen. Only clicking navigates.
- Direct Start-menu launches can omit CDP. Store/Appx startup remains experimental.
- This prototype was tested on one Windows desktop. Desktop updates can affect link navigation. [Compatibility notes](COMPATIBILITY.md).

For a broken link, run `python -m fragment_links doctor` from `module/`. [Troubleshooting](REPAIR.md) · [Compatibility](COMPATIBILITY.md).

## Development

```powershell
python -m unittest discover -s tests -v
node --test tests/bridge.test.cjs
python scripts/package.py C:/output/codex-links-to-chat-text.zip
```

Packaging checks versions and relative documentation links, and writes a SHA-256 checksum. [Release checks and demo](docs/ACCEPTANCE.md) · [Agent documentation index](llms.txt) · [Changelog](CHANGELOG.md).

[MIT license](LICENSE). Not affiliated with OpenAI.
