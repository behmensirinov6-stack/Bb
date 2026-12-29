import asyncio
import os
import sys
import logging
import re

from telethon import TelegramClient, events, Button
from telethon.sessions import StringSession

logging.basicConfig(
    stream=sys.stdout,
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)

log = logging.getLogger("sandiq_bot")


def require_env(name):
    value = os.getenv(name, "").strip()

    if not value:
        log.error("Environment yoxdur: %s", name)
        sys.exit(1)

    return value


API_ID = int(require_env("API_ID"))
API_HASH = require_env("API_HASH")
SESSION_STRING = require_env("SESSION_STRING")
BOT_TOKEN = require_env("BOT_TOKEN")
EXTRA_SOURCE = int(require_env("EXTRA_SOURCE_CHAT_ID"))
TARGET_CHAT = int(require_env("TARGET_CHAT_ID"))


# Mənbə qrupunu oxuyan userbot
userbot = TelegramClient(
    StringSession(SESSION_STRING),
    API_ID,
    API_HASH,
    auto_reconnect=True,
    connection_retries=None,
    retry_delay=5,
)

# Hədəf qrupa mesaj göndərən bot
bot = TelegramClient(
    "sender_bot",
    API_ID,
    API_HASH,
    auto_reconnect=True,
    connection_retries=None,
    retry_delay=5,
)


def extract(pattern, text):

    result = re.search(
        pattern,
        text,
        re.IGNORECASE
    )

    if result:
        return result.group(1).strip()

    return None


def format_message(text):

    username = extract(
        r"(?:TT[- ]?ID|İstifadəçi)\s*[:>]\s*@?([\w.]+)",
        text
    )

    colors = {
        "SARI": ("🟡", "Sarı"),
        "MOR": ("🟣", "Mor"),
        "MAVI": ("🔵", "Mavi"),
        "MAVİ": ("🔵", "Mavi"),
        "YAŞIL": ("🟢", "Yaşıl"),
        "YEŞİL": ("🟢", "Yaşıl"),
        "QIRMIZI": ("🔴", "Qırmızı"),
        "KIRMIZI": ("🔴", "Qırmızı"),
    }

    color_name = None
    color_emoji = None

    for name, values in colors.items():

        if re.search(
            r"\b" + name + r"\b",
            text,
            re.IGNORECASE
        ):

            color_emoji, color_name = values
            break

    box = extract(
        r"(?:BOX|ÇANTA|CANTA)\s*:\s*(\d+\s*/\s*\d+)",
        text
    )

    ratio = extract(
        r"(?:RATIO|Qazanma əmsalı)\s*:\s*([\d.,]+)",
        text
    )

    viewers = extract(
        r"(?:İZLEYİCİ|İZLƏYİCİ)(?: sayı)?\s*:\s*([\d.,]+)",
        text
    )

    chance = extract(
        r"(?:ŞANS|Qazanma ehtimalı)\s*:\s*%?\s*([\d.,]+)",
        text
    )

    if not all([
        username,
        color_name,
        box,
        ratio,
        viewers,
        chance
    ]):

        log.info("Uyğun olmayan mesaj.")
        return None

    box = re.sub(r"\s+", "", box)

    return (
        f"🎁 TİKTOK CANLI YAYIM MÜKAFATI\n\n"
        f"👤 İstifadəçi: @{username}\n"
        f"{color_emoji} {color_name} çanta: {box}\n"
        f"📊 Qazanma əmsalı: {ratio}x\n"
        f"👁 İzləyici sayı: {viewers}\n"
        f"🎯 Qazanma ehtimalı: %{chance}\n\n"
        f"━━━━━━━━━━━━━━━━━━\n\n"
        f"📢 Mükafatdan yararlanmaq üçün "
        f"canlı yayıma keçid edin.\n\n"
        f"🤖 Bot: @TikTokSandiqAzBot\n"
        f"🇦🇿 TİKTOK SANDIQ AZ"
    )


def get_live_url(message):

    if not message.buttons:
        return None

    for row in message.buttons:

        for button in row:

            name = (button.text or "").lower()
            url = getattr(button, "url", None)

            # Yalnız Yayına Git butonu
            if "yayına git" in name or "yayina git" in name:

                if url and url.startswith(
                    ("https://", "http://")
                ):
                    return url

    return None


@userbot.on(events.NewMessage(chats=EXTRA_SOURCE))
async def on_source_message(event):

    try:

        text = event.message.raw_text or ""

        log.info(
            "Yeni mənbə mesajı: %s",
            event.message.id
        )

        if not text:
            return

        chat = await event.get_chat()

        if getattr(chat, "noforwards", False):

            log.warning(
                "Mənbədə məzmun qorunması aktivdir."
            )

            return

        new_message = format_message(text)

        if not new_message:
            return

        live_url = get_live_url(event.message)

        if not live_url:

            log.warning(
                "Yayına Git linki tapılmadı."
            )

            return

        await bot.send_message(
            TARGET_CHAT,
            new_message,
            buttons=[
                [
                    Button.url(
                        "🔗 CANLI YAYIMA KEÇ",
                        live_url
                    )
                ]
            ],
            link_preview=False
        )

        log.info(
            "Mesaj uğurla göndərildi: %s",
            event.message.id
        )

    except Exception:

        log.exception("Mesaj göndərmə xətası")


async def handle_http(reader, writer):

    try:

        await reader.read(1024)

        writer.write(
            b"HTTP/1.1 200 OK\r\n"
            b"Content-Length: 2\r\n"
            b"Connection: close\r\n\r\n"
            b"OK"
        )

        await writer.drain()

    except Exception:
        pass

    finally:
        writer.close()


async def start_health_server():

    port = int(os.getenv("PORT", "10000"))

    server = await asyncio.start_server(
        handle_http,
        "0.0.0.0",
        port
    )

    log.info("Health server aktiv: %s", port)

    return server


async def main():

    await start_health_server()

    await bot.start(bot_token=BOT_TOKEN)

    bot_me = await bot.get_me()

    log.info("Göndərən bot: @%s", bot_me.username)

    await userbot.start()

    me = await userbot.get_me()

    log.info("Userbot aktivdir: %s", me.first_name)

    await userbot.get_dialogs()

    # Hədəf qrupu botun tanımasını yoxla
    await bot.get_entity(TARGET_CHAT)

    log.info("Mənbə qrup: %s", EXTRA_SOURCE)

    log.info("Hədəf qrup: %s", TARGET_CHAT)

    log.info("Sistem aktivdir. Mesaj gözlənilir...")

    await asyncio.gather(
        userbot.run_until_disconnected(),
        bot.run_until_disconnected()
    )


if __name__ == "__main__":

    try:
        asyncio.run(main())

    except KeyboardInterrupt:

        log.info("Bot dayandırıldı.")

    except Exception:

        log.exception("Proqram dayandı")

        sys.exit(1)
