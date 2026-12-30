import asyncio
import os
import sys
import logging
import re

from telethon import TelegramClient, events
from telethon.sessions import StringSession
from telethon.tl.functions.updates import GetStateRequest

# =========================
# LOG
# =========================

logging.basicConfig(
    stream=sys.stdout,
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

log = logging.getLogger("sandiq_bot")


# =========================
# ENV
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

NORMAL_SOURCE = int(require_env("EXTRA_SOURCE_CHAT_ID"))
NORMAL_TARGET = int(require_env("TARGET_CHAT_ID"))

VIP_SOURCE = int(os.getenv("VIP_SOURCE_CHAT_ID", "0") or "0")
VIP_TARGET = int(os.getenv("VIP_TARGET_CHAT_ID", "0") or "0")


# =========================
# CLIENTS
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
    receive_updates=True
)

bot = TelegramClient(
    StringSession(),
    API_ID,
    API_HASH,
    auto_reconnect=True,
    connection_retries=None,
    request_retries=5,
    retry_delay=5,
    timeout=20,
    receive_updates=True
)

system_ready = False


# =========================
# FORMAT
# =========================

def extract(pattern, text):
    result = re.search(pattern, text, re.IGNORECASE)
    return result.group(1).strip() if result else None


def get_live_url(message):
    text = message.raw_text or ""

    match = re.search(
        r"https?://[^\s<>]+",
        text,
        re.IGNORECASE
    )

    if match:
        url = match.group(0).rstrip(".,)")
        if "tiktok.com/" in url.lower():
            return url

    if message.buttons:
        for row in message.buttons:
            for button in row:
                url = getattr(button, "url", None)

                if url and "tiktok.com/" in url.lower():
                    return url

    return None


def format_message(message):
    text = message.raw_text or ""

    username = extract(
        r"(?:TT[- ]?ID|İstifadəçi|gönderen)"
        r"\s*[:>]\s*@?([\w.\-]+)",
        text
    )

    time_info = extract(
        r"(?:TIME|ZAMAN|SÜRE)\s*:\s*([^\n]+)",
        text
    )

    box = extract(
        r"(?:BOX|SANDIQ|KUTU)\s*:\s*(\d+\s*/\s*\d+)",
        text
    )

    viewers = extract(
        r"👀\s*:?\s*(\d+)",
        text
    )

    ratio = extract(
        r"(?:RATIO|ƏMSAL|ORAN)"
        r"\s*:\s*([\d.,]+)",
        text
    )

    country = extract(
        r"Ratio[^\n]*?([\U0001F1E6-\U0001F1FF]{2})",
        text
    )

    live = extract(
        r"(?:☁️?\s*Live|LIVE INFO)\s*:\s*([^\n]+)",
        text
    )

    live_url = get_live_url(message)

    # Əsas məlumat yoxdursa göndərmə
    if not all([username, box, viewers, ratio, live_url]):
        log.info("Uyğun olmayan mesaj: %s", message.id)
        return None

    # Mənbədə olmayan məlumat uydurulmur
    if not time_info or not live:
        log.info(
            "TIME və ya LIVE məlumatı yoxdur: %s",
            message.id
        )
        return None

    box = re.sub(r"\s+", "", box)

    country_text = f" {country}" if country else ""

    return (
        f"• TT-ID > {username}\n"
        f"•⏳TIME: {time_info}\n"
        f"•🎁 BOX: {box} 👀 {viewers}\n"
        f"•⚖️ Ratio: {ratio} xu 🔥{country_text}\n"
        f"{live_url}\n"
        f"•☁️Live: {live}"
    )


# =========================
# HANDLER
# =========================

async def handle(event, target):
    try:
        if not event.message.raw_text:
            return

        log.info(
            "Mesaj gəldi: %s",
            event.message.id
        )

        new_message = format_message(event.message)

        if not new_message:
            return

        await bot.send_message(
            target,
            new_message,
            link_preview=False
        )

        log.info(
            "Göndərildi: %s → %s",
            event.message.id,
            target
        )

    except Exception:
        log.exception("Mesaj göndərmə xətası")


# =========================
# NORMAL
# =========================

@userbot.on(events.NewMessage(chats=NORMAL_SOURCE))
async def on_normal(event):
    await handle(event, NORMAL_TARGET)


# =========================
# VIP
# =========================

if VIP_SOURCE and VIP_TARGET:

    @userbot.on(events.NewMessage(chats=VIP_SOURCE))
    async def on_vip(event):
        await handle(event, VIP_TARGET)


# =========================
# HEALTH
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
            body = b"OK"
        else:
            status = b"503 Service Unavailable"
            body = b"OFFLINE"

        writer.write(
            b"HTTP/1.1 " + status
            + b"\r\nContent-Length: "
            + str(len(body)).encode()
            + b"\r\nConnection: close\r\n\r\n"
            + body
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

    log.info("Health server port=%s", port)


# =========================
# MONITOR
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
                "Bot bağlantısı kəsildi."
            )

        await asyncio.wait_for(
            userbot(GetStateRequest()),
            timeout=30
        )

        await asyncio.wait_for(
            bot.get_me(),
            timeout=30
        )

        log.info("Telegram bağlantıları aktivdir.")


async def watch_disconnect(client, name):
    await client.disconnected

    raise ConnectionError(
        f"{name} bağlantısı bağlandı."
    )


async def run_system():
    tasks = [
        asyncio.create_task(monitor_connections()),
        asyncio.create_task(
            watch_disconnect(userbot, "Userbot")
        ),
        asyncio.create_task(
            watch_disconnect(bot, "Bot")
        )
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


async def disconnect_all():
    await asyncio.gather(
        userbot.disconnect(),
        bot.disconnect(),
        return_exceptions=True
    )


# =========================
# MAIN
# =========================

async def main():
    global system_ready

    await start_health_server()

    while True:
        system_ready = False

        try:
            log.info("Telegram bağlantıları qurulur...")

            await bot.start(bot_token=BOT_TOKEN)

            bot_me = await bot.get_me()

            log.info(
                "Göndərən bot: @%s",
                bot_me.username
            )

            await userbot.connect()

            if not await userbot.is_user_authorized():
                log.error(
                    "SESSION_STRING etibarsızdır."
                )

                await asyncio.sleep(60)
                continue

            me = await userbot.get_me()

            log.info(
                "Userbot aktivdir: %s",
                me.first_name
            )

            await userbot.get_dialogs()
            await userbot.get_entity(NORMAL_SOURCE)

            if VIP_SOURCE and VIP_TARGET:
                await userbot.get_entity(VIP_SOURCE)

            await bot.get_dialogs()
            await bot.get_entity(NORMAL_TARGET)

            if VIP_SOURCE and VIP_TARGET:
                await bot.get_entity(VIP_TARGET)

            log.info(
                "Normal: %s → %s",
                NORMAL_SOURCE,
                NORMAL_TARGET
            )

            if VIP_SOURCE and VIP_TARGET:
                log.info(
                    "VIP: %s → %s",
                    VIP_SOURCE,
                    VIP_TARGET
                )

            system_ready = True

            log.info("SİSTEM AKTİVDİR.")

            await run_system()

        except asyncio.CancelledError:
            raise

        except Exception:
            log.exception(
                "10 saniyədən sonra yenidən qoşulacaq."
            )

        finally:
            system_ready = False
            await disconnect_all()

        await asyncio.sleep(10)


if __name__ == "__main__":
    try:
        asyncio.run(main())

    except KeyboardInterrupt:
        pass

    except Exception:
        log.exception("Proqram dayandı.")
        sys.exit(1)
