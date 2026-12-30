"""
🇦🇿 TİKTOK SANDIQ AZ — Userbot → Bot relay
===========================================
Mənbədən oxuyur, formatlayır, hədəfə göndərir.
Protected Content olsa belə, send_message ilə işləyir.
"""

import asyncio
import os
import sys
import logging
import re

from telethon import TelegramClient, events, Button
from telethon.sessions import StringSession
from telethon.tl.functions.updates import GetStateRequest


# =========================
# LOG SISTEMI
# =========================

logging.basicConfig(
    stream=sys.stdout,
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)

log = logging.getLogger("sandiq_bot")


# =========================
# ENVIRONMENT
# =========================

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


# =========================
# TELEGRAM USERBOT
# =========================

userbot = TelegramClient(
    StringSession(SESSION_STRING),
    API_ID,
    API_HASH,
    auto_reconnect=True,
    connection_retries=None,
    request_retries=5,
    retry_delay=5,
    timeout=20,
    receive_updates=True,
)


# =========================
# GONDEREN BOT
# =========================

bot = TelegramClient(
    StringSession(),
    API_ID,
    API_HASH,
    auto_reconnect=True,
    connection_retries=None,
    request_retries=5,
    retry_delay=5,
    timeout=20,
    receive_updates=True,
)


system_ready = False


# =========================
# MELUMATLARI OXU
# =========================

def extract(pattern, text):

    result = re.search(
        pattern,
        text,
        re.IGNORECASE
    )

    if result:
        return result.group(1).strip()

    return None


# =========================
# MESAJ FORMATI
# =========================

def format_message(text):

    username = extract(
        r"(?:TT[- ]?ID|İstifadəçi|gönderen)\s*[:>]\s*@?([\w.]+)",
        text
    )

    box = extract(
        r"(?:BOX|SANDIQ|ÇANTA|CANTA|kutu)\s*:\s*(\d+\s*/\s*\d+)",
        text
    )

    ratio = extract(
        r"(?:RATIO|Qazanma əmsalı|oran)\s*:\s*([\d.,]+)\s*x?",
        text
    )

    viewers = extract(
        r"(?:İZLEYİCİ|İZLƏYİCİ|izleyici|👀)(?:\s*(?:sayı|sayı­sı))?\s*:\s*([\d.,]+)",
        text
    )

    chance = extract(
        r"(?:ŞANS|Qazanma ehtimalı|şans)\s*:\s*%?\s*([\d.,]+)",
        text
    )

    if not all([
        username,
        box,
        ratio,
        viewers,
        chance
    ]):

        log.info("Uyğun olmayan mesaj. Göndərilmədi.")
        return None

    box = re.sub(r"\s+", "", box)

    ratio = ratio.replace(",", ".")
    chance = chance.replace(",", ".")

    message = (
        "🎁 TİKTOK CANLI YAYIM MÜKAFATI\n\n"

        f"👤 İstifadəçi: @{username}\n"
        f"📦 Sandıq: {box}\n"
        f"📊 Qazanma əmsalı: {ratio}x\n"
        f"👁 İzləyici sayı: {viewers}\n"
        f"🎯 Qazanma ehtimalı: %{chance}\n\n"

        "━━━━━━━━━━━━━━━━━━\n\n"

        "📢 Mükafatdan yararlanmaq üçün\n"
        "canlı yayıma keçid edin.\n\n"

        "🤖 Bot: @TikTokSandiqAzBot\n"
        "🇦🇿 TİKTOK SANDIQ AZ"
    )

    return message


# =========================
# CANLI YAYIM LINKI
# =========================

def get_live_url(message):

    if not message.buttons:
        return None

    for row in message.buttons:

        for button in row:

            name = (button.text or "").lower()

            url = getattr(button, "url", None)

            if (
                "yayına git" in name
                or "yayina git" in name
                or "canlı yayıma keç" in name
                or "canli yayima kec" in name
                or "link" in name
            ):

                if url and url.startswith("https://"):
                    return url

    return None


# =========================
# YENI MESAJLARI IZLE
# =========================

@userbot.on(
    events.NewMessage(chats=EXTRA_SOURCE)
)
async def on_source_message(event):

    try:

        text = event.message.raw_text or ""

        log.info(
            "Yeni mənbə mesajı: %s",
            event.message.id
        )

        if not text:
            return

        # Məzmun qorunması yoxlaması SİLİNDİ
        # (send_message ilə işləyir)

        # Mesajı formatla
        new_message = format_message(text)

        if not new_message:
            return

        # Canlı yayım linkini götür
        live_url = get_live_url(event.message)

        if not live_url:

            log.warning(
                "Canlı yayım linki tapılmadı. "
                "Mesaj göndərilmədi."
            )

            return

        # Hədəf qrupa göndər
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

        log.exception(
            "Mesaj göndərmə xətası"
        )


# =========================
# HEALTH CHECK
# =========================

async def handle_http(reader, writer):

    global system_ready

    try:

        await asyncio.wait_for(
            reader.read(1024),
            timeout=10
        )

        if (
            system_ready
            and userbot.is_connected()
            and bot.is_connected()
        ):

            status = b"200 OK"
            body = b"Bot aktivdir"

        else:

            status = b"503 Service Unavailable"
            body = b"Bot offline"

        writer.write(
            b"HTTP/1.1 " + status + b"\r\n"
            + b"Content-Length: "
            + str(len(body)).encode()
            + b"\r\n"
            + b"Connection: close\r\n\r\n"
            + body
        )

        await writer.drain()

    except Exception:
        pass

    finally:

        writer.close()

        try:
            await writer.wait_closed()
        except Exception:
            pass


async def start_health_server():

    port = int(os.getenv("PORT", "10000"))

    server = await asyncio.start_server(
        handle_http,
        "0.0.0.0",
        port
    )

    log.info(
        "Health server aktiv: %s",
        port
    )

    return server


# =========================
# BAGLANTI YOXLAMASI
# =========================

async def monitor_connections():

    while True:

        await asyncio.sleep(60)

        if not userbot.is_connected():

            raise ConnectionError(
                "Userbot bağlantısı kəsildi."
            )

        if not bot.is_connected():

            raise ConnectionError(
                "Göndərən bot bağlantısı kəsildi."
            )

        await asyncio.wait_for(
            userbot(GetStateRequest()),
            timeout=30
        )

        await asyncio.wait_for(
            bot(GetStateRequest()),
            timeout=30
        )

        log.info(
            "Telegram bağlantıları aktivdir."
        )


# =========================
# DISCONNECT MONITOR
# =========================

async def watch_disconnect(client, name):

    await client.disconnected

    raise ConnectionError(
        f"{name} bağlantısı bağlandı."
    )


async def run_system():

    tasks = [
        asyncio.create_task(
            monitor_connections()
        ),

        asyncio.create_task(
            watch_disconnect(
                userbot,
                "Userbot"
            )
        ),

        asyncio.create_task(
            watch_disconnect(
                bot,
                "Göndərən bot"
            )
        ),
    ]

    try:

        await asyncio.gather(*tasks)

    finally:

        for task in tasks:
            task.cancel()

        await asyncio.gather(
            *tasks,
            return_exceptions=True
        )


# =========================
# BAGLANTILARI TEMIZLE
# =========================

async def disconnect_all():

    await asyncio.gather(
        userbot.disconnect(),
        bot.disconnect(),
        return_exceptions=True
    )


# =========================
# ESAS SISTEM
# =========================

async def main():

    global system_ready

    server = await start_health_server()

    while True:

        system_ready = False

        try:

            log.info(
                "Telegram bağlantıları qurulur..."
            )

            # Gonderen bot
            await bot.start(
                bot_token=BOT_TOKEN
            )

            bot_me = await bot.get_me()

            log.info(
                "Göndərən bot: @%s",
                bot_me.username
            )

            # Userbot
            await userbot.connect()

            if not await userbot.is_user_authorized():

                log.error(
                    "SESSION_STRING etibarsızdır."
                )

                await disconnect_all()

                await asyncio.sleep(60)

                continue

            me = await userbot.get_me()

            log.info(
                "Userbot aktivdir: %s",
                me.first_name
            )

            # Mənbə qrup
            await userbot.get_dialogs()

            await userbot.get_entity(
                EXTRA_SOURCE
            )

            # Hədəf qrup
            try:

                await bot.get_entity(
                    TARGET_CHAT
                )

            except ValueError:

                await bot.get_dialogs()

                await bot.get_entity(
                    TARGET_CHAT
                )

            log.info(
                "Mənbə qrup: %s",
                EXTRA_SOURCE
            )

            log.info(
                "Hədəf qrup: %s",
                TARGET_CHAT
            )

            system_ready = True

            log.info(
                "SİSTEM AKTİVDİR. "
                "Mesaj gözlənilir..."
            )

            await run_system()

        except asyncio.CancelledError:

            log.info("Sistem dayandırıldı.")

            raise

        except Exception:

            log.exception(
                "Bağlantı xətası. "
                "10 saniyədən sonra yenidən qoşulacaq."
            )

        finally:

            system_ready = False

            await disconnect_all()

        await asyncio.sleep(10)


# =========================
# START
# =========================

if __name__ == "__main__":

    try:

        asyncio.run(main())

    except KeyboardInterrupt:

        log.info("Bot dayandırıldı.")

    except Exception:

        log.exception(
            "Proqram dayandı."
        )

        sys.exit(1)
