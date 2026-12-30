import os
import re
import asyncio
from telethon import TelegramClient, events
from telethon.sessions import StringSession

# ================= AYARLAR =================

API_ID = int(os.environ.get("API_ID", "0"))
API_HASH = os.environ.get("API_HASH", "")

SESSION = (
    os.environ.get("SESSION_STRING")
    or os.environ.get("STRING_SESSION")
    or os.environ.get("SESSION")
    or ""
)

BOT_TOKEN = os.environ.get("BOT_TOKEN", "")

EXTRA_SOURCE_CHAT_ID = int(
    os.environ.get("EXTRA_SOURCE_CHAT_ID", "0")
)

VIP_SOURCE_CHAT_ID = int(
    os.environ.get("VIP_SOURCE_CHAT_ID", "0")
)

TARGET_CHAT_ID = int(
    os.environ.get("TARGET_CHAT_ID", "0")
)

VIP_TARGET_CHAT_ID = int(
    os.environ.get("VIP_TARGET_CHAT_ID", "0")
)

PORT = int(os.environ.get("PORT", "10000"))

# ================= CLIENT =================

userbot = TelegramClient(
    StringSession(SESSION),
    API_ID,
    API_HASH
)

bot = TelegramClient(
    "bot",
    API_ID,
    API_HASH
)

# ================= TIKTOK LIVE LINK =================

def get_live_url(message):

    text = message.raw_text or ""

    match = re.search(
        r"https?://(?:www\.)?tiktok\.com/@[a-zA-Z0-9._]+/live/?(?:\?[^\s]*)?",
        text,
        re.I
    )

    if match:
        return match.group(0)

    # Mətnə əlavə edilmiş gizli linkləri yoxla
    if message.entities:
        for entity in message.entities:

            url = getattr(entity, "url", None)

            if url and re.fullmatch(
                r"https?://(?:www\.)?tiktok\.com/@[a-zA-Z0-9._]+/live/?(?:\?[^\s]*)?",
                url,
                re.I
            ):
                return url

    # Mesaj düyməsindəki linki yoxla
    if message.buttons:
        for row in message.buttons:
            for button in row:

                url = getattr(button, "url", None)

                if url and re.fullmatch(
                    r"https?://(?:www\.)?tiktok\.com/@[a-zA-Z0-9._]+/live/?(?:\?[^\s]*)?",
                    url,
                    re.I
                ):
                    return url

    return None

# ================= MESAJI GÖNDƏR =================

async def handle(event, target_id):

    try:

        text = event.raw_text or ""

        # BAG mesajlarını göndərmə
        if re.search(r"\bBAG\s*:", text, re.I):
            print("BAG mesajı keçildi")
            return

        # Yalnız BOX mesajları
        if not re.search(r"\bBOX\s*:", text, re.I):
            print("BOX deyil, keçildi")
            return

        # Mənbədəki həqiqi LIVE linkini tap
        live_url = get_live_url(event.message)

        if not live_url:
            print("LIVE linki yoxdur, keçildi")
            return

        # Əgər link düymədədirsə, mətnə əlavə et
        if live_url not in text:
            text += f"\n{live_url}"

        # Mesajı olduğu kimi göndər
        await bot.send_message(
            target_id,
            text,
            link_preview=False
        )

        print("Mesaj göndərildi:", target_id)
        print("LIVE:", live_url)

    except Exception as e:

        print("Göndərmə xətası:", str(e))

# ================= NORMAL =================

@userbot.on(
    events.NewMessage(chats=EXTRA_SOURCE_CHAT_ID)
)
async def normal_handler(event):

    await handle(event, TARGET_CHAT_ID)

# ================= VIP =================

@userbot.on(
    events.NewMessage(chats=VIP_SOURCE_CHAT_ID)
)
async def vip_handler(event):

    await handle(event, VIP_TARGET_CHAT_ID)

# ================= RENDER HEALTH =================

async def health_handler(reader, writer):

    try:

        await reader.read(1024)

        writer.write(
            b"HTTP/1.1 200 OK\r\n"
            b"Content-Type: text/plain\r\n"
            b"Connection: close\r\n\r\n"
            b"Bot aktivdir"
        )

        await writer.drain()

    except Exception as e:

        print("Health xətası:", e)

    finally:

        writer.close()
        await writer.wait_closed()

async def health_server():

    server = await asyncio.start_server(
        health_handler,
        "0.0.0.0",
        PORT
    )

    print("Health server aktivdir")

    async with server:
        await server.serve_forever()

# ================= MONITOR =================

async def monitor():

    while True:

        try:

            if not userbot.is_connected():

                print("Userbot yenidən qoşulur")

                await userbot.connect()

            if not bot.is_connected():

                print("Bot yenidən qoşulur")

                await bot.connect()

        except Exception as e:

            print("Monitor xətası:", e)

        await asyncio.sleep(30)

# ================= START =================

async def main():

    await userbot.start()

    await bot.start(bot_token=BOT_TOKEN)

    print("Userbot aktivdir")
    print("Bot aktivdir")
    print("Normal sistem aktivdir")
    print("VIP sistem aktivdir")
    print("Yalnız linkli BOX mesajları aktivdir")

    await asyncio.gather(
        health_server(),
        monitor(),
        userbot.run_until_disconnected()
    )

if __name__ == "__main__":

    while True:

        try:

            asyncio.run(main())

        except Exception as e:

            print("Sistem xətası:", e)

            import time
            time.sleep(10)
