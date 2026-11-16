---
name: chat-text-links
description: Find and link to original user or assistant passages in local Codex desktop chats, or diagnose this module's unavailable bridge.
---

Use `search_history` with the actual local chat UUID and a distinctive phrase. It returns genuine user/assistant message IDs and snippets from all persisted history. Use role="user" or role="assistant" to filter. Complete coverage requires reaching the final page; an error is not an empty result. Do not invent missing IDs.

Call `create_link` with that ID and the exact visible quote. Do not calculate DOM offsets from Markdown. The runtime CDP adapter resolves the quote against rendered text, including UTF-16 and code-control handling. If the same quote occurs repeatedly, supply an explicitly chosen occurrence or use a longer unique quote.

The returned localhost URL can be placed in chat, a document, or tldraw. It is local to the machine running the resolver and its saved state. The URL is a capability: do not publish links to private passages without the user's request.

Search and link creation must never switch the user's chat, scroll, focus, highlight or open a browser tab. After creation, insert the URL in the response and let the user click it. Never call the internal navigate function, request the URL via HTTP, invoke the click binding or otherwise trigger a transition to test a link automatically.

`saved_not_navigated` means saved. `check_link` verifies the saved binding without navigation; `binding_verified` does not prove the rendered quote matches. Exact rendered matching, hydration, focus and highlight happen only when the user clicks the link. The MCP tools intentionally expose no navigation command. Never substitute a copied-quote page as proof of original navigation.

In the main Codex chat, an active runtime click relay performs the jump without a browser tab. Elsewhere, normal HTTP fallback may open a temporary page; only that exact page closes after success. A failed HTTP jump leaves a diagnostic page. Do not describe the link as a new native button or claim no-tab behavior in untested hosts. The local resolver must be running.

If `bridge_status` is unavailable, follow [the repair prompt](../../REPAIR.md). Do not send annotation envelopes, self-prompts, create a chat/turn, simulate input, modify global instructions or install the failed archive patch. Enabling CDP and restarting the app require applicable authorization; ordinary link creation does not authorize those actions. Preserve saved link IDs during repair.

The MCP connection starts the shared runtime. It reconnects while Codex is open and exits after a 90-second CDP disconnection grace. No logon task is needed. Do not restart Codex to repair this module. Source upgrades require restarting only the owned resolver; old links and database identity must survive.

If CDP is missing, call prepare_launch to return a command for review. It does not change shortcuts or restart the app. Do not claim Appx forwarding or immediate startup before they are verified.
