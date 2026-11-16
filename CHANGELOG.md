# 0.6.0

- Rename to Codex Links to Chat Text; preserve internal binding identity and saved URLs.
- Portable module/data layout and canonical MCP/runtime entry.
- Load persistent CDP configuration automatically in MCP processes.
- Start the shared resolver on MCP connection; retire it after desktop CDP disconnect grace.
- Add read-only prepare_launch tool and explicit portable/Appx launch helper.
- Remove obsolete ASAR patch implementation and its diagnostic-only tests.
- No scheduled task installed by the bundle setup.

Live app restart, Appx forwarding, cold navigation and mouse hardware acceptance remain separate checks.
