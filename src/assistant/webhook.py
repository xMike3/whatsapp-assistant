"""FastAPI webhook server for the WhatsApp Cloud API.

GET  /webhook  answers Meta's verification challenge.
POST /webhook  checks X-Hub-Signature-256, stores incoming text messages, returns 200.
"""

from __future__ import annotations

import json
import logging

from fastapi import FastAPI, Query, Request, Response
from fastapi.responses import PlainTextResponse

from assistant.config import Settings
from assistant.parsing import parse_text_messages
from assistant.security import same_secret, valid_signature
from assistant.store import MessageStore

logger = logging.getLogger("assistant.webhook")

# Meta's webhook payloads are at most 3 MB. Anything bigger is refused unread.
MAX_BODY_BYTES = 4 * 1024 * 1024


def create_app(settings: Settings, store: MessageStore | None = None) -> FastAPI:
    # No /docs or /openapi.json: this server is reachable from the internet via the tunnel.
    app = FastAPI(title="whatsapp-assistant", docs_url=None, redoc_url=None, openapi_url=None)
    store = store or MessageStore(settings.db_path)

    @app.get("/webhook")
    def verify(
        mode: str = Query("", alias="hub.mode"),
        token: str = Query("", alias="hub.verify_token"),
        challenge: str = Query("", alias="hub.challenge"),
    ) -> Response:
        if mode == "subscribe" and same_secret(token, settings.verify_token):
            logger.info("Webhook verified by Meta")
            return PlainTextResponse(challenge)
        logger.warning("Webhook verification refused")
        return Response(status_code=403)

    @app.post("/webhook")
    async def receive(request: Request) -> Response:
        body = bytearray()
        async for chunk in request.stream():
            body.extend(chunk)
            if len(body) > MAX_BODY_BYTES:
                logger.warning("Webhook POST refused: body too large")
                return Response(status_code=413)

        # The signature is checked on the raw bytes before anything else touches the body.
        if not valid_signature(
            bytes(body), request.headers.get("x-hub-signature-256"), settings.app_secret
        ):
            logger.warning("Webhook POST refused: bad or missing signature")
            return Response(status_code=403)

        try:
            payload = json.loads(body)
        except ValueError:
            logger.warning("Webhook POST refused: body is not JSON")
            return Response(status_code=400)

        messages = parse_text_messages(payload)
        new = store.save(messages)
        # Never log message text or phone numbers.
        logger.info("Webhook POST: %d text message(s), %d new", len(messages), new)
        return Response(status_code=200)

    return app
