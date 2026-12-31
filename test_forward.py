import os
import re
import asyncio
import time

from telethon import TelegramClient, events
from telethon.sessions import StringSession


# ============== AYARLAR ==============

API_ID = int(os.getenv("API_ID"))
API_HASH = os.getenv("API_HASH")

SESSION_STRING = (
    os.getenv("SESSION_STRING")
    or os.getenv("STRING_SESSION")
    or os.getenv("SESSION")
)

SOURCE_CHAT_ID = int(os.getenv("SOURCE_CHAT_ID"))
TARGET_CHAT_ID = int(os.getenv("TARGET_CHAT_ID"))

PORT = int(os.getenv("PORT", "10000"))


# ============== TELEGRAM ==============

userbot = TelegramClient(
    StringSession(SESSION_STRING),
    API_ID,
    API_HASH
)


# ============== KÖMƏKÇİLƏR ==============

def extract(pattern, text, default="-"):
    result = re.search(
        pattern,
        text,
        re.IGNORECASE | re.MULTILINE
    )

    if result:
        return result.group(1).strip()

    return default


def clean_username(username):
    username = username.strip().lstrip("@")

    if re.fullmatch(r"[a-zA-Z0-9._]+", username):
        return username

    return None


def get_real_live_url(msg):
    text = msg.message or ""

    # Göndərən istifadəçi adını tap
    sender = extract(
        r"gönderen\s*:\s*@?([^\s\n]+)",
        text,
        ""
    )

    username = clean_username(sender)

    if username:
        return f"https://www.tiktok.com/@{username}/live"

    # Mesajda birbaşa TikTok LIVE linki varsa
    links = re.findall(
        r"https?://[^\s]+",
        text
    )

    for link in links:
        if re.search(
            r"^https?://(?:www\.)?tiktok\.com/",
            link,
            re.I
        ):
            return link

    return None


# ============== MESAJ FORMATI ==============

def format_message(text, live_url):

    sender = extract(
        r"gönderen\s*:\s*([^\n]+)",
        text
    )

    box = extract(
        r"(?:mor\s*çanta|kutu|çanta)\s*:\s*([^\n]+)",
        text
    )

    viewers = extract(
        r"izleyici\s*:\s*([^\n]+)",
        text
    )

    ratio = extract(
        r"oran\s*:\s*([^\n]+)",
        text
    )

    chance = extract(
        r"şans\s*:\s*([^\n]+)",
        text
    )

    comment = extract(
        r"(?:yorum|comment|şərh)\s*:\s*([^\n]+)",
        text
    )

    country = extract(
        r"ülke\s*:\s*([^\n]+)",
        text
    )

    remaining = extract(
        r"(?:kalan\s*süre|remaining\s*time|qalan\s*müddət)\s*:\s*([^\n]+)",
        text
    )

    return (
        f"👨‍✈️ gönderen: {sender}\n"
        f"🟣 mor çanta: {box}\n"
        f"👀 izleyici: {viewers}\n"
        f"📈 oran: {ratio}\n"
        f"🎯 şans: {chance}\n"
        f"💬 yorum: {comment}\n"
        f"🌍 ülke: {country}\n"
        f"⏱ kalan süre: {remaining}\n"
        f"🔗 link: {live_url}"
    )


# ============== MESAJ YÖNLƏNDİRMƏ ==============

@userbot.on(events.NewMessage(chats=SOURCE_CHAT_ID))
async def handler(event):

    try:
        msg = event.message
        text = msg.message or ""

        if not text:
            return

        # BAG mesajlarını keç
        if re.search(r"\bBAG\s*:", text, re.I):
            print("BAG mesajı keçildi", flush=True)
            return

        live_url = get_real_live_url(msg)

        if not live_url:
            print("TikTok LIVE linki tapılmadı", flush=True)
            return

        formatted = format_message(
            text,
            live_url
        )

        await userbot.send_message(
            TARGET_CHAT_ID,
            formatted,
            link_preview=False
        )

        print(
            f"Canlı göndərildi: {live_url}",
            flush=True
        )

    except Exception as e:
        print(
            "Yönləndirmə xətası:",
            repr(e),
            flush=True
        )


# ============== HEALTH SERVER ==============

async def health_handler(reader, writer):

    try:
        await reader.read(1024)

        writer.write(
            b"HTTP/1.1 200 OK\r\n"
            b"Content-Type: text/plain; charset=utf-8\r\n"
            b"Connection: close\r\n"
            b"\r\n"
            b"Bot aktivdir"
        )

        await writer.drain()

    except Exception as e:
        print("Health xətası:", e, flush=True)

    finally:
        writer.close()
        await writer.wait_closed()


async def health_server():

    server = await asyncio.start_server(
        health_handler,
        "0.0.0.0",
        PORT
    )

    print(
        f"Health server aktivdir: {PORT}",
        flush=True
    )

    async with server:
        await server.serve_forever()


# ============== START ==============

async def main():

    health_task = asyncio.create_task(
        health_server()
    )

    try:
        await userbot.connect()

        if not await userbot.is_user_authorized():
            print(
                "SESSION_STRING etibarsızdır!",
                flush=True
            )
            return

        print("============================")
        print("Userbot aktivdir")
        print("BAG filtri aktivdir")
        print("TikTok LIVE sistemi aktivdir")
        print("DuckDNS linkləri deaktivdir")
        print(f"Mənbə: {SOURCE_CHAT_ID}")
        print(f"Hədəf: {TARGET_CHAT_ID}")
        print("============================", flush=True)

        await userbot.run_until_disconnected()

    except Exception as e:
        print(
            "Bağlantı xətası:",
            repr(e),
            flush=True
        )

    finally:
        health_task.cancel()

        if userbot.is_connected():
            await userbot.disconnect()


if __name__ == "__main__":

    while True:
        try:
            asyncio.run(main())

        except KeyboardInterrupt:
            break

        except Exception as e:
            print(
                "Sistem xətası:",
                str(e),
                flush=True
            )

        time.sleep(10)
