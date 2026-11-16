# Codex Fragment Links

This is a small desktop integration experiment, not a task tracker or tldraw replacement.

- Keep link storage and source targets independent of the host adapter. Never reassign an existing link ID to another passage.
- Search, creation and validation never navigate. Navigation is reserved for the user's click. Never auto-test a URL via HTTP, CDP binding, or internal navigate calls. MCP exposes check_link, not open_link.
- No synthetic chat messages, composer manipulation, input simulation, transcript edits or model API calls. The bridge can only resolve/navigate a target and report status.
- Read REPAIR.md for adapter failures. Do not describe an offline test or successful IPC delivery as a live navigation result.
- Keep private transcripts, app bundles, link databases, tokens and machine paths out of Git and release ZIPs. Tests must use synthetic data or a locally supplied app archive.
- Run `python -m unittest discover -s tests -v` and `node --test tests/bridge.test.cjs`. Run `node --check` on staged patched modules for a changed adapter.
- Use the runtime CDP adapter. Do not install the historical ASAR candidate: it failed the desktop's archive-integrity check. Do not change app resources, executable integrity settings or CSP. Do not restart the user's app merely to finish development.
- A return URL may close only its own exact browser page after confirmed native navigation. Never close unrelated tabs or substitute the copied quote page for the original.
- This package has no automatic repair guarantee or standing maintainer. Report compatibility and acceptance evidence accurately; do not assign maintenance duties to the user.
