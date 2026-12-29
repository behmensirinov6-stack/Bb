"""
Test: Userbot başqa qrupdan mesajı götürüb mənbə qrupuna yönləndirir.
Protected kanal xətası olmadan, send_message ilə.
"""

import asyncio
import os
import sys
import logging

from telethon import TelegramClient, events
from telethon.sessions import StringSession

logging.basicConfig(
    stream=sys.stdout,
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)
log = logging.getLogger("test_forward")


def require_env(name: str) -> str:
    value = os.getenv(name, "").strip()
    if not value:
        log.error("Environment dəyişəni yoxdur: %s", name)
        sys.exit(1)
    return value


API_ID = int(require_env("API_ID"))
API_HASH = require_env("API_HASH")
SESSION_STRING = require_env("SESSION_STRING")
EXTRA_SOURCE = int(require_env("EXTRA_SOURCE_CHAT_ID"))
TARGET_CHAT = int(require_env("TARGET_CHAT_ID"))

client = TelegramClient(
    StringSession(SESSION_STRING),
    API_ID,
    API_HASH,
    connection_retries=None,
    retry_delay=5,
    auto_reconnect=True,
)


@client.on(events.NewMessage(chats=EXTRA_SOURCE))
async def on_extra_source(event):
    log.info("Mesaj gəldi: id=%s", event.message.id)
    text = event.message.raw_text or ""
    log.info("Mətn: %s", text[:200])
    if not text:
        return

    try:
        # forward_messages əvəzinə send_message
        await client.send_message(TARGET_CHAT, text)
        log.info("✅ Göndərildi: %s → %s", EXTRA_SOURCE, TARGET_CHAT)
    except Exception as e:
        log.error("❌ Xəta: %s", e)


async def handle_http(reader, writer):
    try:
        await reader.read(1024)
        writer.write(b"HTTP/1.1 200 OK\r\nContent-Length: 2\r\n\r\nOK")
        await writer.drain()
    except Exception:
        pass
    finally:
        writer.close()


async def start_health_server():
    port = int(os.getenv("PORT", "10000"))
    await asyncio.start_server(handle_http, "0.0.0.0", port)
    log.info("Health server port=%s", port)


async def main():
    await start_health_server()
    await client.start()
    me = await client.get_me()
    log.info("Userbot: %s", me.first_name)
    await client.get_dialogs()
    log.info("İzlənir: %s → Yönləndirilir: %s", EXTRA_SOURCE, TARGET_CHAT)
    await client.run_until_disconnected()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
    except Exception:
        log.exception("Proqram dayandı")
        sys.exit(1)
