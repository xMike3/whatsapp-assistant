# whatsapp-assistant

WhatsApp Business assistant that drafts replies with Claude, using the owner's context and rules.
Nothing is sent without approval. See PLAN.md.

## Run

```
uv sync
uv run assistant serve          # webhook server on 127.0.0.1:8000 (config/settings.yaml)
uv run pytest                   # tests (synthetic data, no real APIs)
uv run ruff check
```

`serve` needs `WHATSAPP_VERIFY_TOKEN` and `WHATSAPP_APP_SECRET` in `.env`.
Incoming text messages are stored in `data/assistant.db` (gitignored).

## Expose it to Meta

```
cloudflared tunnel --url http://localhost:8000
```

Callback URL in Meta: `https://<tunnel-host>/webhook`. A quick tunnel gets a new
URL each time it starts, so update the URL in Meta when it changes.
