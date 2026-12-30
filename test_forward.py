import os
import re
import asyncio
from urllib.parse import quote

from telethon import TelegramClient, events, Button
from telethon.sessions import StringSession


# ================= AYARLAR =================

API_ID = int(os.getenv("API_ID", "0"))
API_HASH = os.getenv("API_HASH", "")

SESSION = (
    os.getenv("SESSION_STRING")
    or os.getenv("STRING_SESSION")
    or os.getenv("SESSION")
    or ""
)

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
NEW_BOT_TOKEN = os.getenv("NEW_BOT_TOKEN", "")

VIP_SOURCE_CHAT_ID = int(
    os.getenv("VIP_SOURCE_CHAT_ID", "0")
)

VIP_TARGET_CHAT_ID = int(
    os.getenv("VIP_TARGET_CHAT_ID", "0")
)

MOR_TARGET_CHAT_ID = -1003232790791

PORT = int(os.getenv("PORT", "10000"))


# ================= CLIENT =================

userbot = TelegramClient(
    StringSession(SESSION),
    API_ID,
    API_HASH
)

vip_bot = TelegramClient(
    "vip_bot",
    API_ID,
    API_HASH
)

mor_bot = TelegramClient(
    "mor_bot",
    API_ID,
    API_HASH
)


# ================= PATTERN =================

LIVE_PATTERN = (
    r"https?://(?:www\.|m\.)?"
    r"tiktok\.com/@[\w.]+/live/?"
    r"(?:\?[^\s]*)?"
)

BAG_PATTERN = (
    r"\bBAG\s*[:>➜→=-]?\s*"
    r"(\d+\s*/\s*\d+)"
)

BOX_PATTERN = (
    r"\bBOX\s*[:>➜→=-]?\s*"
    r"(\d+\s*/\s*\d+)"
)


def find_live(message):

    text = message.raw_text or ""

    match = re.search(
        LIVE_PATTERN,
        text,
        re.I
    )

    if match:
        return match.group(0)

    for entity in message.entities or []:

        url = getattr(entity, "url", None)

        if url and re.fullmatch(
            LIVE_PATTERN,
            url,
            re.I
        ):
            return url

    for row in message.buttons or []:

        for button in row:

            url = getattr(button, "url", None)

            if url and re.fullmatch(
                LIVE_PATTERN,
                url,
                re.I
            ):
                return url

    return None


def find_username(text, live_url=None):

    patterns = [
        r"(?:TT[\s_-]*ID|TikTok ID|Username|User ID)"
        r"\s*[:>➜→=-]\s*@?([\w.]+)",

        r"(?:👤|👑)\s*@?([\w.]+)",

        r"@([\w.]+)"
    ]

    for pattern in patterns:

        match = re.search(
            pattern,
            text,
            re.I
        )

        if match:
            return match.group(1)

    if live_url:

        match = re.search(
            r"tiktok\.com/@([\w.]+)",
            live_url,
            re.I
        )

        if match:
            return match.group(1)

    return None


def find_value(pattern, text, default="-"):

    match = re.search(
        pattern,
        text,
        re.I
    )

    if match:
        return match.group(1).strip()

    return default


# ================= MOR FORMAT =================

def format_mor(message):

    text = message.raw_text or ""
    live_url = find_live(message)

    bag = re.search(
        BAG_PATTERN,
        text,
        re.I
    )

    if not bag:
        return None, None

    username = find_username(
        text,
        live_url
    )

    bag_value = re.sub(
        r"\s+",
        "",
        bag.group(1)
    )

    time_data = find_value(
        r"\bTIME\s*[:>➜→=-]\s*([^\n\r•]+)",
        text
    )

    viewers = find_value(
        r"👀\s*([\d.,KkMm]+)",
        text
    )

    ratio = find_value(
        r"Ratio\s*[:>➜→=-]\s*([\d.,]+)",
        text
    )

    flag_match = re.search(
        r"[\U0001F1E6-\U0001F1FF]{2}",
        text
    )

    flag = (
        flag_match.group(0)
        if flag_match else ""
    )

    region = find_value(
        r"Rankings\s*[:>➜→=-]?\s*([^\n\r•]+)",
        text
    )

    duration = "-"
    clock = "-"

    if time_data != "-":

        parts = re.split(
            r"\s+[-–—]\s+",
            time_data,
            maxsplit=1
        )

        duration = parts[0].strip()

        if len(parts) > 1:
            clock = parts[1].strip()

    username_text = (
        f"@{username}"
        if username else "Tapılmadı"
    )

    formatted = (
        "🟪 MOR SADIK — YENİ CANLI\n\n"
        f"👤 TikTok ID: {username_text}\n"
        f"⏳ Müddət: {duration}\n"
        f"🕒 Saat: {clock}\n"
        f"🎁 Sandıq: {bag_value}\n"
        f"👀 İzləyici: {viewers}\n"
        f"⚖️ Əmsal: {ratio}\n"
        f"🏅 Region: {flag} {region}\n\n"
        "🔔 Yeni canlı yayımları qaçırmamaq "
        "üçün bildirişləri aktiv edin."
    )

    if live_url:
        button_url = live_url

    elif username:
        button_url = (
            "https://www.tiktok.com/search?q="
            + quote(username, safe="")
        )

    else:
        button_url = None

    return formatted, button_url


# ================= VIP GÖNDƏR =================

async def send_vip(event):

    try:

        text = event.raw_text or ""

        live_url = find_live(event.message)

        if not live_url:

            print(
                "VIP: Canlı linki tapılmadı",
                flush=True
            )

            return

        if live_url not in text:
            text += f"\n\n{live_url}"

        await vip_bot.send_message(
            VIP_TARGET_CHAT_ID,
            text,
            parse_mode=None,
            link_preview=False
        )

        print(
            "VIP BOX göndərildi",
            flush=True
        )

    except Exception as e:

        print(
            f"VIP XƏTASI: {type(e).__name__}: {e}",
            flush=True
        )


# ================= MOR GÖNDƏR =================

async def send_mor(event):

    try:

        formatted, url = format_mor(
            event.message
        )

        if not formatted:

            print(
                "MOR: BAG məlumatı tapılmadı",
                flush=True
            )

            return

        kwargs = {
            "parse_mode": None,
            "link_preview": False
        }

        if url:

            kwargs["buttons"] = [
                [
                    Button.url(
                        "🔎 TikTok-da canlıya bax",
                        url
                    )
                ]
            ]

        await mor_bot.send_message(
            MOR_TARGET_CHAT_ID,
            formatted,
            **kwargs
        )

        print(
            "MOR SADIK BAG göndərildi",
            flush=True
        )

    except Exception as e:

        print(
            f"MOR XƏTASI: {type(e).__name__}: {e}",
            flush=True
        )


# ================= MƏNBƏ QRUP =================

@userbot.on(
    events.NewMessage(chats=VIP_SOURCE_CHAT_ID)
)
async def source_handler(event):

    text = event.raw_text or ""

    print(
        f"Yeni mənbə mesajı: {text[:250]}",
        flush=True
    )

    tasks = []

    if re.search(
        BAG_PATTERN,
        text,
        re.I
    ):

        tasks.append(
            send_mor(event)
        )

    if re.search(
        BOX_PATTERN,
        text,
        re.I
    ):

        tasks.append(
            send_vip(event)
        )

    if not tasks:

        print(
            "Mesaj BOX və BAG deyil",
            flush=True
        )

        return

    await asyncio.gather(
        *tasks,
        return_exceptions=True
    )


# ================= HEALTH =================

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

    if not all([
        API_ID,
        API_HASH,
        SESSION,
        BOT_TOKEN,
        NEW_BOT_TOKEN,
        VIP_SOURCE_CHAT_ID,
        VIP_TARGET_CHAT_ID
    ]):

        raise ValueError(
            "Render Environment ayarları natamamdır!"
        )

    await userbot.start()

    print(
        "Userbot aktivdir",
        flush=True
    )

    await vip_bot.start(
        bot_token=BOT_TOKEN
    )

    print(
        "VIP bot aktivdir",
        flush=True
    )

    await mor_bot.start(
        bot_token=NEW_BOT_TOKEN
    )

    print(
        "MOR SADIK bot aktivdir",
        flush=True
    )

    source = await userbot.get_entity(
        VIP_SOURCE_CHAT_ID
    )

    mor_target = await mor_bot.get_entity(
        MOR_TARGET_CHAT_ID
    )

    print(
        f"Mənbə: {getattr(source, 'title', VIP_SOURCE_CHAT_ID)}",
        flush=True
    )

    print(
        f"MOR hədəf: {getattr(mor_target, 'title', MOR_TARGET_CHAT_ID)}",
        flush=True
    )

    print(
        "Sistem tam aktivdir. Yeni mesaj gözlənilir...",
        flush=True
    )

    await asyncio.gather(
        health_server(),
        userbot.run_until_disconnected()
    )


async def runner():

    while True:

        try:

            await main()

        except Exception as e:

            print(
                f"SİSTEM XƏTASI: {type(e).__name__}: {e}",
                flush=True
            )

        print(
            "10 saniyə sonra yenidən başladılır...",
            flush=True
        )

        await asyncio.sleep(10)


if __name__ == "__main__":

    asyncio.run(runner())
