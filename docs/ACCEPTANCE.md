# Release acceptance

Automated checks use synthetic data and never follow a live /r/ URL.

- [ ] Python storage, protocol, ownership, lifecycle and install/move tests pass.
- [ ] JavaScript quote matching, hydration, preview filtering and Back tests pass.
- [ ] ZIP reproduces, has portable manifests, and excludes private data/paths.
- [ ] Installed MCP exposes the new instructions and all five tools.
- [ ] User closes desktop and launches through the bundle (or integrated launcher).
- [ ] Before any agent prompt, an existing saved link reveals the original quote.
- [ ] Mouse Back restores the source position.
- [ ] A same-chat link followed by mouse Back restores the link position without an extra tab jump; a subsequent ordinary Back still works.
- [ ] In another chat, an ordinary recall request triggers history retrieval and links.
- [ ] In another chat, a deliverable based on prior decisions includes source links without prompting, and a follow-up can reuse them.
- [ ] A cold old chat and a user-message quote work on first click.

A subprocess protocol test does not prove host discovery. A healthy CDP endpoint does not prove the resolver, relay, or navigation works. Record actual acceptance in release notes, not assumed checkmarks.

After these pass: make a short English demo using a deliberately created sample conversation, then prepare publication. No language changes or demo chats are needed during installation.

## Short English demonstration (after acceptance)

Use an English UI and a separate sample workspace project, **Where Were We?**, with invented content. The project is making a board that collects unfinished work from chats. Create the demo chats only for the recording.

1. Seed **Board Design** with “Each card shows the next step and a link to the original discussion.” Seed **Capture Rules** with “Add a card when we explicitly defer a decision. Skip passing ideas.”
   Give the assistant real material to recover. In **Board Design**, defer deciding how cards are sorted and what happens when a source link stops working. In **Capture Rules**, defer deciding when a card should be marked done.
2. In **Project Check-in**, ask “Where were we on the board?” Show a brief recap with a link to the capture rule.
3. Follow up with “Put together the first three items for the demo board based on what we agreed.” Show source links even though the prompt did not ask for them.
4. Click the link to **Board Design**, show the original sentence highlighted, and press Back to return to the checklist.
5. End with the project name and installation link. Aim for 30–45 seconds.

Record the actual candidate build. Put the demo inline or behind one thumbnail near the README opening only after the recording exists. Do not stage fake successful navigation.

## Publication checklist

Keep user-facing notes to behavior changes and known limitations. Keep investigation history and machine-specific recovery notes private. Reuse this checklist rather than adding a separate roadmap, demo document or contributors essay.

- Review the ZIP, its checksum, local documentation links and version agreement.
- Check the plain-English README as a new user; verify dependency and launch requirements.
- Complete the live acceptance items above; do not publish an untested cold-start claim.
- Prepare a draft release for the exact tested commit and attach the same checked ZIP.
- Use a short GitHub description, for example: "Let Codex find earlier discussions and link to exact text in local chats."
- Suggested topics: codex, chat-history, mcp, plugin, deep-links, windows, cdp.
- Publish the approved release, then update the existing feature-request issue with the demo and measured limitations.

A clean checkout must be able to run the tests and packaging without the user's desktop profile. CI can automate those commands; it cannot replace live desktop acceptance. No public upload or repository-setting change is implied by preparing these files.
