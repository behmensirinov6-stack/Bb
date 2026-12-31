import os
import re
import asyncio
import urllib.request
import urllib.error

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


# ================= TOKEN LİNKİNİ AÇIB REAL LİNK TAP =================

def resolve_redirect(url: str, max_hops: int = 5) -> str | None:
    """
    Redirect zəncirini izləyib son URL-i qaytarır.
    Yalnız http/https linklər üçün işləyir.
    """
    current = url
    for _ in range(max_hops):
        try:
            req = urllib.request.Request(
                current,
                method="HEAD",
                headers={"User-Agent": "Mozilla/5.0"}
            )
            with urllib.request.urlopen(req, timeout=10) as resp:
                final = resp.geturl()
                if final == current:
                    break
                current = final
        except urllib.error.HTTPError as e:
            # 3xx redirect-də geturl() yenə işləyir
            final = e.geturl() if hasattr(e, "geturl") else None
            if final and final != current:
                current = final
                continue
            break
        except Exception as e:
            print(f"Redirect xətası ({current[:60]}...): {e}", flush=True)
            break
    return current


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
    """Mesajdan bütün URL-ləri topla: düymələr, entity-lər, mətn."""
    urls = []
    text = msg.message or ""

    # Düymələr
    for row in getattr(msg.reply_markup, "rows", []) or []:
        for button in getattr(row, "buttons", []) or []:
            u = getattr(button, "url", None)
            if u:
                urls.append(u)

    # Entity-lər
    for entity in msg.entities or []:
        u = getattr(entity, "url", None)
        if u:
            urls.append(u)

    # Mətn
    for u in re.findall(r"https?://[^\s]+", text):
        urls.append(u)

    # Təkrar sil
    seen = set()
    unique = []
    for u in urls:
        if u not in seen:
            seen.add(u)
            unique.append(u)
    return unique


def get_real_live_url(msg) -> str | None:
    """
    1. Birbaşa real TikTok linki varsa — qaytar
    2. Yoxdursa, tokenli linki açıb redirect-dən real linki tap
    """
    urls = find_urls_in_message(msg)

    # Əvvəl birbaşa real TikTok linki axtar
    for u in urls:
        if is_real_tiktok(u):
            return u

    # Yoxdursa, tokenli linkləri aç
    for u in urls:
        if is_device_token_url(u):
            print(f"Token linki açılır: {u[:80]}...", flush=True)
            final = resolve_redirect(u)
            print(f"Redirect nəticəsi: {final}", flush=True)
            if final and is_real_tiktok(final):
                return final

    return None


# ================= FORMAT =================

def extract(pattern, text, default="-"):
    m = re.search(pattern, text, re.I | re.M)
    return m.group(1).strip() if m else default


def format_message(text: str, live_url: str) -> str:
    sender = extract(r"gönderen\s*:\s*([^\n]+)", text)
    box    = extract(r"kutu\s*:\s*([^\s]+)", text)
    viewers = extract(r"izleyici\s*:\s*([^\s]+)", text)
    ratio  = extract(r"oran\s*:\s*([\d.,]+)", text)
    chance = extract(r"şans\s*:\s*([^\n]+)", text)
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

        # Real TikTok live linkini tap (tokenli linki açaraq)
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
