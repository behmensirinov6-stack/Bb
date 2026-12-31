import os
import re
import asyncio
import urllib.request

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


def is_device_token_url(url: str) -> bool:
    if not url:
        return False
    low = url.lower()
    return (
        "duckdns.org" in low
        or "goto?token=" in low
        or "katil?token=" in low
        or "tiktok-user." in low
    )


def is_real_tiktok(url: str) -> bool:
    if not url:
        return False
    low = url.lower()
    return "tiktok.com" in low and not is_device_token_url(low)


def find_urls_in_message(msg) -> list[str]:
    urls = []
    text = msg.message or ""

    for row in getattr(msg.reply_markup, "rows", []) or []:
        for button in getattr(row, "buttons", []) or []:
            u = getattr(button, "url", None)
            if u:
                urls.append(u)

    for entity in msg.entities or []:
        u = getattr(entity, "url", None)
        if u:
            urls.append(u)

    for u in re.findall(r"https?://[^\s]+", text):
        urls.append(u)

    seen = set()
    unique = []
    for u in urls:
        if u not in seen:
            seen.add(u)
            unique.append(u)
    return unique


def fetch_html(url: str, timeout: int = 10) -> str | None:
    try:
        req = urllib.request.Request(
            url,
            headers={
                "User-Agent": (
                    "Mozilla/5.0 (Linux; Android 10) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/120.0 Mobile Safari/537.36"
                ),
                "Accept": "text/html,application/xhtml+xml",
            }
        )
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.read().decode("utf-8", errors="replace")
    except Exception as e:
        print(f"HTML fetch xətası: {e}", flush=True)
        return None


def extract_tiktok_from_html(html: str) -> str | None:
    if not html:
        return None

    # 1. Birbaşa tiktok.com linkləri
    for m in re.findall(r"https?://[^\s\"'<>]*tiktok\.com[^\s\"'<>]*", html):
        return m

    # 2. JavaScript redirect
    for m in re.findall(
        r"""(?:location(?:\.href)?|location\.replace|location\.assign)\s*[=(]\s*["']([^"']+)["']""",
        html
    ):
        if "tiktok.com" in m.lower():
            return m

    # 3. meta refresh
    for m in re.findall(
        r'<meta[^>]+http-equiv=["\']?refresh["\']?[^>]+content=["\'][^"\']*url=([^"\';]+)',
        html, re.I
    ):
        if "tiktok.com" in m.lower():
            return m

    return None


def get_real_live_url(msg) -> str | None:
    text = msg.message or ""
    urls = find_urls_in_message(msg)

    # 1. Birbaşa real TikTok linki
    for u in urls:
        if is_real_tiktok(u):
            return u

    # 2. Tokenli linki açıb HTML-dən çıxar
    for u in urls:
        if is_device_token_url(u):
            print(f"Token linki açılır: {u[:80]}...", flush=True)
            html = fetch_html(u)
            if html:
                print(f"HTML uzunluq: {len(html)}", flush=True)
                real = extract_tiktok_from_html(html)
                if real:
                    print(f"HTML-dən tapıldı: {real}", flush=True)
                    return real
                print("HTML-də tiktok.com linki yoxdur", flush=True)
                print("HTML başlanğıc:", repr(html[:300]), flush=True)
            break

    # 3. Username-dən link qur (fallback)
    sender = extract(r"gönderen\s*:\s*@?([^\s\n]+)", text, "")
    if sender:
        clean = sender.lstrip("@").strip()
        if clean and clean != "-":
            return f"https://www.tiktok.com/@{clean}/live"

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

        if re.search(r"\bBAG\s*:", text, re.I):
            print("BAG mesajı keçildi", flush=True)
            return

        live_url = await asyncio.to_thread(get_real_live_url, msg)

        if not live_url:
            print("Real TikTok live linki tapılmadı", flush=True)
            return

        formatted = format_message(text, live_url)

        await userbot.send_message(
            TARGET_CHAT_ID,
            formatted,
            link_preview=False
        )

        print("Canlı yayım göndərildi →", TARGET_CHAT_ID, flush=True)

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
        print("Token link resolver aktivdir", flush=True)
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
