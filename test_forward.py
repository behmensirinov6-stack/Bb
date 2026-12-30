import os
import re
import json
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

BOT_TOKEN = os.getenv("BOT_TOKEN")

FREE_SOURCE_CHAT_ID = int(
    os.getenv("FREE_SOURCE_CHAT_ID")
    or os.getenv("EXTRA_SOURCE_CHAT_ID")
)

FREE_TARGET_CHAT_ID = int(
    os.getenv("FREE_TARGET_CHAT_ID", "-1005927108320")
)

VIP_SOURCE_CHAT_ID = int(
    os.getenv("VIP_SOURCE_CHAT_ID")
)

VIP_TARGET_CHAT_ID = int(
    os.getenv("VIP_TARGET_CHAT_ID")
)

# ===== YENİ: bir mənbə, bir hədəf =====
SINGLE_SOURCE_CHAT_ID = int(os.getenv("SINGLE_SOURCE_CHAT_ID"))
SINGLE_TARGET_CHAT_ID = int(os.getenv("SINGLE_TARGET_CHAT_ID"))

PORT = int(os.getenv("PORT", "10000"))


# ================= TELEGRAM =================

userbot = TelegramClient(
    StringSession(SESSION_STRING),
    API_ID,
    API_HASH
)


# ================= TÜRKÇE lower =================

def tr_lower(s: str) -> str:
    return (
        s.replace("İ", "i")
         .replace("I", "i")
         .replace("Ş", "ş")
         .replace("Ğ", "ğ")
         .replace("Ü", "ü")
         .replace("Ö", "ö")
         .replace("Ç", "ç")
         .lower()
    )


# ================= LINK TAP =================

def get_live_url(message):

    text = message.message or ""

    # 1. Yayına Git düyməsini tap
    for row in getattr(message.reply_markup, "rows", []) or []:

        for button in getattr(row, "buttons", []) or []:

            button_text = tr_lower(
                getattr(button, "text", "") or ""
            )

            url = getattr(
                button, "url", None
            )

            if "yayına git" in button_text:

                if url:

                    print(
                        "Yayına Git linki tapıldı",
                        flush=True
                    )

                    return url

    # 2. Digər düymələrdə TikTok linki
    for row in getattr(message.reply_markup, "rows", []) or []:

        for button in getattr(row, "buttons", []) or []:

            url = getattr(
                button, "url", None
            )

            if url and "tiktok.com" in url.lower():

                return url

    # 3. Mesajın içində gizli linklər
    for entity in message.entities or []:

        url = getattr(entity, "url", None)

        if url and "tiktok.com" in url.lower():

            return url

    # 4. Mətn içindəki linklər
    urls = re.findall(
        r"https?://[^\s]+",
        text
    )

    for url in urls:

        if "tiktok.com" in url.lower():

            return url

    return None


# ================= MƏLUMAT TAP =================

def extract(pattern, text, default="-"):

    match = re.search(
        pattern,
        text,
        re.I | re.M
    )

    if match:

        return match.group(1).strip()

    return default


# ================= FREE FORMAT =================

def format_message(text, live_url):

    username = extract(
        r"TT-ID\s*[>:]\s*([^\s]+)",
        text
    )

    time = extract(
        r"T[İI]ME\s*:\s*([^\n]+)",
        text
    )

    box = extract(
        r"BOX\s*:\s*([^\s]+)",
        text
    )

    viewers = extract(
        r"BOX\s*:\s*[^\s]+\s*👀\s*([^\s]+)",
        text
    )

    ratio = extract(
        r"Ratio\s*:\s*([\d.]+)",
        text
    )

    live = extract(
        r"Live\s*:\s*([^\n]+)",
        text,
        "TikTok LIVE"
    )

    flag_match = re.search(
        r"[\U0001F1E6-\U0001F1FF]{2}",
        text
    )

    flag = flag_match.group(0) if flag_match else "🌍"

    if not live_url:

        return None

    return (
        f"• TT-ID > {username}\n"
        f"•⏳ TIME: {time}\n"
        f"•🎁 BOX: {box} 👀 {viewers}\n"
        f"•⚖️ Ratio: {ratio} xu 🔥 {flag}\n"
        f"{live_url}\n"
        f"•☁️ Live: {live}"
    )


# ================= SARI BOT FORMAT =================

def format_sari_bot(text, live_url):

    username = extract(
        r"TT-ID\s*[>:]\s*([^\s]+)",
        text
    )

    time = extract(
        r"T[İI]ME\s*:\s*([^\n]+)",
        text
    )

    box = extract(
        r"BOX\s*:\s*([^\s]+)",
        text
    )

    ratio = extract(
        r"RAT[İI]O\s*:\s*([\d.]+)",
        text
    )

    chance = extract(
        r"ŞANS\s*:\s*([^\n]+)",
        text
    )

    viewers = extract(
        r"[İI]ZLEY[İI]C[İI]\s*:\s*([^\n]+)",
        text
    )

    admin = extract(
        r"YÖNET[İI]C[İI]\s*:\s*([^\s]+)",
        text
    )

    return (
        f"🟡 SARI BOT\n"
        f"• TT-ID > {username}\n"
        f"•⌛️ TİME: {time}\n"
        f"•🎁 BOX: {box}\n"
        f"•⚖️ RATİO: {ratio} xu\n"
        f"•🎯 ŞANS: {chance}\n"
        f"•👥 İZLEYİCİ: {viewers}\n"
        f"•👨‍💼 YÖNETİCİ: {admin}\n"
        f"🔗 {live_url}"
    )


# ================= BOT API =================

def send_message_sync(target_id, text):

    url = (
        f"https://api.telegram.org/"
        f"bot{BOT_TOKEN}/sendMessage"
    )

    data = json.dumps({
        "chat_id": target_id,
        "text": text,
        "disable_web_page_preview": True
    }).encode("utf-8")

    request = urllib.request.Request(
        url,
        data=data,
        headers={
            "Content-Type": "application/json"
        }
    )

    with urllib.request.urlopen(
        request,
        timeout=20
    ) as response:

        return json.loads(
            response.read().decode("utf-8")
        )


async def send_message(target_id, text):

    return await asyncio.to_thread(
        send_message_sync,
        target_id,
        text
    )


# ================= MESAJLARI İŞLƏ =================

async def handle(event, target_id, vip=False):

    try:

        msg = event.message

        # reply_markup boşdursa yenidən çək
        if msg.reply_markup is None:

            try:

                msg = await userbot.get_messages(
                    event.chat_id, ids=event.id
                )

            except Exception:

                pass

        text = msg.message or ""

        # BAG mesajlarını göndərmə
        if re.search(
            r"\bBAG\s*:",
            text,
            re.I
        ):

            print(
                "BAG mesajı keçildi",
                flush=True
            )

            return

        # Yalnız BOX mesajları
        if not re.search(
            r"\bBOX\s*:",
            text,
            re.I
        ):

            return

        live_url = get_live_url(msg)

        # LIVE linki yoxdursa göndərmə
        if not live_url:

            print(
                "LIVE linki yoxdur",
                flush=True
            )

            return

        # SARI BOT mesajları
        if "SARI BOT" in text.upper():

            formatted = format_sari_bot(
                text,
                live_url
            )

        elif vip:

            # VIP orijinal mesaj
            formatted = text

            if live_url not in formatted:

                formatted += f"\n{live_url}"

        else:

            # Free xüsusi format
            formatted = format_message(
                text,
                live_url
            )

            if not formatted:

                return

        await send_message(
            target_id,
            formatted
        )

        if "SARI BOT" in text.upper():

            print(
                "SARI BOT mesajı göndərildi",
                target_id,
                flush=True
            )

        elif vip:

            print(
                "VIP mesajı göndərildi",
                target_id,
                flush=True
            )

        else:

            print(
                "FREE mesajı göndərildi",
                target_id,
                flush=True
            )

    except urllib.error.HTTPError as e:

        error = e.read().decode(
            "utf-8",
            errors="replace"
        )

        print(
            "Telegram göndərmə xətası:",
            error,
            flush=True
        )

    except Exception as e:

        print(
            "Göndərmə xətası:",
            str(e),
            flush=True
        )


# ================= FREE MƏNBƏ =================

@userbot.on(
    events.NewMessage(
        chats=FREE_SOURCE_CHAT_ID
    )
)
async def free_handler(event):

    await handle(
        event,
        FREE_TARGET_CHAT_ID,
        vip=False
    )


# ================= VIP MƏNBƏ =================

@userbot.on(
    events.NewMessage(
        chats=VIP_SOURCE_CHAT_ID
    )
)
async def vip_handler(event):

    await handle(
        event,
        VIP_TARGET_CHAT_ID,
        vip=True
    )


# ================= SINGLE MƏNBƏ =================

@userbot.on(
    events.NewMessage(
        chats=SINGLE_SOURCE_CHAT_ID
    )
)
async def single_handler(event):

    await handle(
        event,
        SINGLE_TARGET_CHAT_ID,
        vip=False
    )


# ================= RENDER HEALTH =================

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

        print(
            "Health xətası:",
            e,
            flush=True
        )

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


# ================= START =================

async def main():

    await userbot.start()

    print(
        "============================",
        flush=True
    )

    print(
        "Userbot aktivdir",
        flush=True
    )

    print(
        "1 Free sistem aktivdir",
        flush=True
    )

    print(
        "1 VIP sistem aktivdir",
        flush=True
    )

    print(
        "1 SINGLE sistem aktivdir",
        flush=True
    )

    print(
        "SARI BOT sistemi aktivdir",
        flush=True
    )

    print(
        "Yayına Git link sistemi aktivdir",
        flush=True
    )

    print(
        "BAG filtri aktivdir",
        flush=True
    )

    print(
        "LIVE link filtri aktivdir",
        flush=True
    )

    print(
        f"FREE mənbə: {FREE_SOURCE_CHAT_ID}",
        flush=True
    )

    print(
        f"FREE hədəf: {FREE_TARGET_CHAT_ID}",
        flush=True
    )

    print(
        f"VIP mənbə: {VIP_SOURCE_CHAT_ID}",
        flush=True
    )

    print(
        f"VIP hədəf: {VIP_TARGET_CHAT_ID}",
        flush=True
    )

    print(
        f"SINGLE mənbə: {SINGLE_SOURCE_CHAT_ID}",
        flush=True
    )

    print(
        f"SINGLE hədəf: {SINGLE_TARGET_CHAT_ID}",
        flush=True
    )

    print(
        "============================",
        flush=True
    )

    await asyncio.gather(
        health_server(),
        userbot.run_until_disconnected()
    )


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

            import time

            time.sleep(10)
