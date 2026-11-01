# PLAN: whatsapp-assistant

## Goal
Someone writes to the assistant's WhatsApp number and asks the owner something →
Claude drafts a reply using the owner's context and rules → the owner approves it from
their own WhatsApp → it is sent. Later, auto-send for topics the owner marks safe.

Sibling project: `../email-swarm` (Gmail/Outlook/WhatsApp-export monitoring). Later the
two can share one orchestrator.

## Phase 0: Meta setup (owner, about 20 min, no code)
1. https://developers.facebook.com: log in with Facebook and register as a developer.
2. **My Apps > Create app**. Pick the WhatsApp use case ("Connect with customers
   through WhatsApp"). Create or pick a Business portfolio when asked.
3. **WhatsApp > API Setup**: Meta gives a free **test number**. Copy the
   **Phone number ID** and the **temporary access token** (it expires after 24 h).
4. In **To**, add the owner's personal number as a test recipient (confirm by code).
5. Send the `hello_world` template to that phone to check it works.
6. **App settings > Basic**: copy the **App secret**.
7. Put the values in `.env` (see `.env.example`). Choose any random `WHATSAPP_VERIFY_TOKEN`.

## Phase 1: Webhook server
- FastAPI app. `GET /webhook` answers Meta's verification challenge using
  `WHATSAPP_VERIFY_TOKEN`. `POST /webhook` checks the signature, parses incoming text
  messages, stores them in SQLite under `data/` (gitignored), and returns 200 quickly.
- A local tunnel (cloudflared or ngrok) gives a public HTTPS URL. Register it in
  **WhatsApp > Configuration > Webhook** and subscribe to `messages`.
- `uv run assistant serve`. Tests with synthetic webhook payloads.

## Phase 2: Reply brain
- `config/assistant.yaml`: owner's names and nicknames, context facts, and rules (tone,
  topics to avoid, when to answer "I'll check and tell you").
- One Claude call per incoming message, with the last few messages of that chat as
  context. Structured output: `is_for_owner`, `should_reply`, `reply`, `reason`,
  `confidence`.
- `uv run assistant draft "message text"` to try it in the terminal without WhatsApp.

## Phase 3: Approval loop (draft mode)
- Each draft goes to the owner's personal number: "Ana asks: … Suggested reply: …
  Answer OK to send it, NO to drop it, or type your own reply."
- OK sends the draft, NO drops it, any other text is sent instead.
- Respect the 24-hour customer service window: free-form replies only within 24 h of the
  person's last message; otherwise say so to the owner.

## Phase 4: Permanent setup
- A permanent token (System User in Meta Business settings) instead of the 24 h token.
- A real number: a personal number in the normal WhatsApp app can't be connected
  directly. Use a dedicated number, or check Meta's current "coexistence" option for
  WhatsApp Business app numbers. Owner decides.
- Deploy to a small always-on host so it works when the PC is off.

## Phase 5: Auto-send (optional)
- Rules in `assistant.yaml` marked `auto: true` send without approval when confidence is
  at or above the threshold. Everything else stays in draft mode.
- A daily log of what was sent and why.
