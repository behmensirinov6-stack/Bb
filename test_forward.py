import asyncio
import os
import sys
import logging
import re

from telethon import TelegramClient, events
from telethon.sessions import StringSession

logging.basicConfig(
    stream=sys.stdout,
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)

log = logging.getLogger("test_forward")


def require_env(name):
    value = os.getenv(name, "").strip()
    if not value:
        log.error("Environment yoxdur: %s", name)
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
    auto_reconnect=True,
    connection_retries=None,
    retry_delay=5,
)


def extract(pattern, text):
    result = re.search(pattern, text, re.IGNORECASE)
    return result.group(1).strip() if result else None


def format_message(text):

    # TT-ID
    username = extract(
        r"TT[- ]?ID\s*[:>]\s*@?([\w.]+)",
        text
    )

    # Çanta rəngi
    colors = {
        "SARI": "🟡",
        "MOR": "🟣",
        "MAVI": "🔵",
        "MAVİ": "🔵",
        "YAŞIL": "🟢",
        "YEŞİL": "🟢",
        "QIRMIZI": "🔴",
        "KIRMIZI": "🔴",
    }

    color = None
    emoji = None

    for name, symbol in colors.items():
        if re.search(r"\b" + name + r"\b", text, re.IGNORECASE):
            color = name
            emoji = symbol
            break

    # Çanta
    box = extract(
        r"(?:BOX|ÇANTA|CANTA)\s*:\s*(\d+\s*/\s*\d+)",
        text
    )

    # Ratio
    ratio = extract(
        r"RATIO\s*:\s*([\d.,]+)",
        text
    )

    # Şans
    chance = extract(
        r"ŞANS\s*:\s*%?\s*(\d+(?:[.,]\d+)?)",
        text
    )

    # İzləyici
    viewers = extract(
        r"(?:İZLEYİCİ|İZLƏYİCİ)\s*:\s*([\d.,]+)",
        text
    )

    # Məlumatlar tam deyilsə göndərmə
    if not all([username, color, box, ratio, chance, viewers]):
        return None

    box = re.sub(r"\s+", "", box)

    return (
        f"•TT-ID: @{username}\n"
        f"•{emoji}~{color}~ÇANTA: {box}\n"
        f"•📈~RATIO: {ratio}x\n"
        f"•👀~İZLEYİCİ: {viewers}\n"
        f"•🎯~ŞANS: %{chance}\n"
        f"—————————-\n"
        f"ANA GRUP: https://"
    )


@client.on(events.NewMessage(chats=EXTRA_SOURCE))
async def on_extra_source(event):

    text = event.message.raw_text or ""

    log.info("Yeni mesaj gəldi: %s", event.message.id)

    if not text:
        return

    # Qorunan mənbələrdən məzmun köçürmə
    chat = await event.get_chat()

    if getattr(chat, "noforwards", False):
        log.warning("Mənbə qrupunda məzmun qorunması aktivdir.")
        return

    new_message = format_message(text)

    if not new_message:
        log.info("Uyğun mesaj deyil, keçildi.")
        return

    try:
        await client.send_message(
            TARGET_CHAT,
            new_message,
            link_preview=False
        )

        log.info("Mesaj uğurla göndərildi.")

    except Exception as e:
        log.error("Göndərmə xətası: %s", e)


async def handle_http(reader, writer):
    try:
        await reader.read(1024)
        writer.write(
            b"HTTP/1.1 200 OK\r\n"
            b"Content-Length: 2\r\n\r\nOK"
        )
        await writer.drain()
    finally:
        writer.close()


async def start_health_server():
    port = int(os.getenv("PORT", "10000"))
    await asyncio.start_server(
        handle_http, "0.0.0.0", port
    )
    log.info("Health server: %s", port)


async def main():
    await start_health_server()
    await client.start()

    me = await client.get_me()

    log.info("Userbot aktivdir: %s", me.first_name)

    await client.get_dialogs()

    log.info("Mənbə: %s", EXTRA_SOURCE)
    log.info("Hədəf: %s", TARGET_CHAT)

    await client.run_until_disconnected()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
    except Exception:
        log.exception("Proqram dayandı")
        sys.exit(1)
