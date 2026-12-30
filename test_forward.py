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

# ================= LINK =================

def get_live_url(message):

    text = message.raw_text or ""

    match = re.search(
        r"https?://(?:www\.)?(?:tiktok\.com|vt\.tiktok\.com|vm\.tiktok\.com)/[^\s]+",
        text,
        re.I
    )

    if match:
        return match.group(0)

    if message.entities:
        for entity in message.entities:
            url = getattr(entity, "url", None)

            if url and "tiktok.com" in url:
                return url

    if message.buttons:
        for row in message.buttons:
            for button in row:
                if button.url and "tiktok.com" in button.url:
                    return button.url

    return None

# ================= MESAJ FORMATI =================

def format_message(text, live_url=None):

    username = re.search(
        r"(?:TT-ID|TikTok ID|Username|User ID)\s*[:>]\s*@?([a-zA-Z0-9._]+)",
        text,
        re.I
    )

    if not username:
        username = re.search(
            r"tiktok\.com/@([a-zA-Z0-9._]+)",
            text,
            re.I
        )

    if not username:
        username = re.search(
            r"@([a-zA-Z0-9._]+)",
            text
        )

    box = re.search(
        r"(?:BOX|Sandıq|Treasure Box)\s*[:>]\s*(\d+\s*/\s*\d+)",
        text,
        re.I
    )

    if not box:
        box = re.search(r"\b\d+\s*/\s*\d+\b", text)

    viewers = re.search(
        r"(?:👀|Viewers|İzləyici)\s*[:>]?\s*(\d+)",
        text,
        re.I
    )

    ratio = re.search(
        r"(?:Ratio|Oran|Əmsal)\s*[:>]\s*([\d.,]+)",
        text,
        re.I
    )

    time = re.search(
        r"(?:TIME|Vaxt)\s*[:>]\s*([^\n\r]+)",
        text,
        re.I
    )

    live = re.search(
        r"(?:☁️\s*)?Live\s*[:>]\s*([^\n\r]+)",
        text,
        re.I
    )

    flag = re.search(
        r"[\U0001F1E6-\U0001F1FF]{2}",
        text
    )

    if not username or not box:
        return None

    username = username.group(1)

    box = re.sub(
        r"\s+",
        "",
        box.group(1) if box.lastindex else box.group(0)
    )

    viewers = viewers.group(1) if viewers else "-"
    ratio = ratio.group(1) if ratio else "-"
    time = time.group(1).strip() if time else "-"
    live = live.group(1).strip() if live else "-"
    flag = flag.group(0) if flag else ""

    if not live_url:
        live_url = f"https://tiktok.com/@{username}/live"

    message = (
        f"• TT-ID > {username}\n"
        f"•⏳TIME: {time}\n"
        f"•🎁 BOX: {box} 👀 {viewers}\n"
        f"•⚖️ Ratio: {ratio} xu 🔥 {flag}\n"
        f"{live_url}\n"
        f"•☁️Live: {live}"
    )

    return message

# ================= FORWARD =================

async def handle(event, target_id):

    try:

        text = event.raw_text or ""

        live_url = get_live_url(event.message)

        formatted = format_message(text, live_url)

        if not formatted:
            print("Mesaj uyğun deyil, keçildi")
            return

        await bot.send_message(
            target_id,
            formatted,
            link_preview=False
        )

        print("Mesaj göndərildi:", target_id)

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

    except:
        pass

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
