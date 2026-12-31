import os
import re
import asyncio

from telethon import TelegramClient, events
from telethon.sessions import StringSession


# ================= AYARLAR =================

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


# ================= TELEGRAM =================

userbot = TelegramClient(
    StringSession(SESSION_STRING),
    API_ID,
    API_HASH
)


# ================= KÖMƏKÇİLƏR =================

def extract(pattern, text, default="-"):
    m = re.search(pattern, text, re.I | re.M)
    return m.group(1).strip() if m else default


def build_tiktok_live(username: str) -> str | None:
    """Username-dən real TikTok live linki qur."""
    if not username:
        return None
    clean = username.strip().lstrip("@").strip()
    if not clean or clean == "-" or " " in clean:
        return None
    return f"https://www.tiktok.com/@{clean}/live"


def get_real_live_url(text: str) -> str | None:
    """Mesaj mətnindən username tapıb real link qur."""

    # 1. "gönderen: @username" formatı
    sender = extract(r"gönderen\s*:\s*@?([^\s\n]+)", text, "")
    link = build_tiktok_live(sender)
    if link:
        return link

    # 2. TT-ID > username
    ttid = extract(r"TT-ID\s*[>:]\s*@?([^\s]+)", text, "")
    link = build_tiktok_live(ttid)
    if link:
        return link

    # 3. Mətndə birbaşa tiktok.com linki
    for u in re.findall(r"https?://[^\s]*tiktok\.com[^\s]*", text, re.I):
        if "duckdns" not in u.lower() and "goto?token" not in u.lower():
            return u

    return None


# ================= FORMAT =================

def format_message(text: str, live_url: str) -> str:
    sender  = extract(r"gönderen\s*:\s*([^\n]+)", text)
    box     = extract(r"kutu\s*:\s*([^\s]+)", text)
    viewers = extract(r"izleyici\s*:\s*([^\s]+)", text)
    ratio   = extract(r"oran\s*:\s*([\d.,]+)", text)
    chance  = extract(r"şans\s*:\s*([^\n]+)", text)
    country = extract(r"ülke\s*:\s*([^\n]+)", text)

    return (
        f"👨‍✈️ gönderen: {sender}\n"
        f"🎁 kutu: {box}\n"
        f"👀 izleyici: {viewers}\n"
        f"📈 oran: {ratio}\n"
        f"🎯 şans: {chance}\n"
        f"🌍 ülke: {country}\n"
        f"🔗 link: {live_url}"
    )


# ================= HANDLER =================

@userbot.on(events.NewMessage(chats=SOURCE_CHAT_ID))
async def handler(event):

    try:
        msg = event.message
        text = msg.message or ""

        # BAG mesajlarını keç
        if re.search(r"\bBAG\s*:", text, re.I):
            print("BAG mesajı keçildi", flush=True)
            return

        live_url = get_real_live_url(text)

        if not live_url:
            print("Username tapılmadı", flush=True)
            return

        formatted = format_message(text, live_url)

        await userbot.send_message(
            TARGET_CHAT_ID,
            formatted,
            link_preview=False
        )

        print("Canlı yayım göndərildi →", TARGET_CHAT_ID, "|", live_url, flush=True)

    except Exception as e:
        print("Yönləndirmə xətası:", repr(e), flush=True)


# ================= HEALTH =================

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
        health_handler, "0.0.0.0", PORT
    )
    print(f"Health server aktivdir: {PORT}", flush=True)
    async with server:
        await server.serve_forever()


# ================= START =================

async def main():

    health_task = asyncio.create_task(health_server())

    try:
        await userbot.connect()

        if not await userbot.is_user_authorized():
            print("SESSION_STRING etibarsızdır!", flush=True)
            return

        print("============================", flush=True)
        print("Userbot aktivdir", flush=True)
        print("BAG filtri aktivdir", flush=True)
        print("TikTok link qurucu aktivdir", flush=True)
        print(f"Mənbə: {SOURCE_CHAT_ID}", flush=True)
        print(f"Hədəf: {TARGET_CHAT_ID}", flush=True)
        print("============================", flush=True)

        await userbot.run_until_disconnected()

    except Exception as e:
        print("Bağlantı xətası:", repr(e), flush=True)

    finally:
        health_task.cancel()


if __name__ == "__main__":
    while True:
        try:
            asyncio.run(main())
        except KeyboardInterrupt:
            break
        except Exception as e:
            print("Sistem xətası:", str(e), flush=True)
            import time
            time.sleep(10)
