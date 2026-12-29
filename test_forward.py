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
    result = re.search(
        pattern, text, re.IGNORECASE
    )
    return result.group(1).strip() if result else None


def format_message(text):

    # İstifadəçi adı
    username = extract(
        r"(?:TT[- ]?ID|İstifadəçi)\s*[:>]\s*@?([\w.]+)",
        text
    )

    # Çanta rəngləri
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
        if re.search(
            r"\b" + name + r"\b",
            text,
            re.IGNORECASE
        ):
            color = name
            emoji = symbol
            break

    # Çanta sayı
    box = extract(
        r"(?:BOX|ÇANTA|CANTA)\s*:\s*(\d+\s*/\s*\d+)",
        text
    )

    # Qazanma əmsalı
    ratio = extract(
        r"(?:RATIO|Qazanma əmsalı)\s*:\s*([\d.,]+)",
        text
    )

    # İzləyici sayı
    viewers = extract(
        r"(?:İZLEYİCİ|İZLƏYİCİ)(?: sayı)?\s*:\s*([\d.,]+)",
        text
    )

    # Qazanma ehtimalı
    chance = extract(
        r"(?:ŞANS|Qazanma ehtimalı)\s*:\s*%?\s*([\d.,]+)",
        text
    )

    if not all([
        username, color, box,
        ratio, viewers, chance
    ]):
        return None

    box = re.sub(r"\s+", "", box)

    if "x" not in ratio.lower():
        ratio += "x"

    return (
        f"🎁 TİKTOK CANLI YAYIM MÜKAFATI\n\n"
        f"👤 İstifadəçi: @{username}\n"
        f"{emoji} {color.capitalize()} çanta: {box}\n"
        f"📊 Qazanma əmsalı: {ratio}\n"
        f"👁 İzləyici sayı: {viewers}\n"
        f"🎯 Qazanma ehtimalı: %{chance}\n\n"
        f"━━━━━━━━━━━━━━━━━━\n\n"
        f"📢 Mükafatdan yararlanmaq üçün "
        f"canlı yayıma keçid edin.\n\n"
        f"🤖 Bot: @TikTokSandiqAzBot\n"
        f"🇦🇿 TİKTOK SANDIQ AZ"
    )


def get_live_url(message):

    if message.buttons:
        for row in message.buttons:
            for button in row:
                if button.url:
                    return button.url

    # Mesajın içində TikTok linki varsa
    match = re.search(
        r"https?://[^\s]+(?:tiktok\.com|tiktokv\.com)[^\s]*",
        message.raw_text or "",
        re.IGNORECASE
    )

    if match:
        return match.group(0)

    return None


@client.on(events.NewMessage(chats=EXTRA_SOURCE))
async def on_extra_source(event):

    text = event.message.raw_text or ""

    log.info("Yeni mesaj: %s", event.message.id)

    if not text:
        return

    chat = await event.get_chat()

    if getattr(chat, "noforwards", False):
        log.warning("Mənbədə məzmun qorunması aktivdir.")
        return

    new_message = format_message(text)

    if not new_message:
        log.info("Uyğun mesaj deyil.")
        return

    live_url = get_live_url(event.message)

    if not live_url:
        log.info("Canlı yayım linki tapılmadı.")
        return

    try:
        # Əvvəlcə butonla göndər
        await client.send_message(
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

        log.info("Mesaj butonla göndərildi.")

    except Exception as e:
        log.warning("Butonla göndərilmədi: %s", e)

        # Userbot butonu dəstəkləməzsə,
        # canlı yayım linkini mətnə əlavə et
        try:
            await client.send_message(
                TARGET_CHAT,
                new_message
                + f"\n\n🔗 CANLI YAYIMA KEÇ:\n{live_url}",
                link_preview=False
            )

            log.info("Mesaj linklə göndərildi.")

        except Exception as error:
            log.error("Göndərmə xətası: %s", error)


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

    await asyncio.start_server(
        handle_http,
        "0.0.0.0",
        port
    )

    log.info("Health server port: %s", port)


async def main():

    await start_health_server()
    await client.start()

    me = await client.get_me()

    log.info("Userbot aktivdir: %s", me.first_name)

    await client.get_dialogs()

    log.info("Mənbə qrup: %s", EXTRA_SOURCE)
    log.info("Hədəf qrup: %s", TARGET_CHAT)

    await client.run_until_disconnected()


if __name__ == "__main__":
    try:
        asyncio.run(main())

    except KeyboardInterrupt:
        pass

    except Exception:
        log.exception("Proqram dayandı")
        sys.exit(1)
