import os
import re
import asyncio

from urllib.parse import quote
from telethon import TelegramClient, events, Button
from telethon.sessions import StringSession


# ================ AYARLAR ================

API_ID = int(os.environ.get("API_ID", "0"))
API_HASH = os.environ.get("API_HASH", "")

SESSION = (
    os.environ.get("SESSION_STRING")
    or os.environ.get("STRING_SESSION")
    or os.environ.get("SESSION")
    or ""
)

# VIP bot tokeni
BOT_TOKEN = os.environ.get("BOT_TOKEN", "")

# MOR SADIK bot tokeni
NEW_BOT_TOKEN = os.environ.get("NEW_BOT_TOKEN", "")

# Hər iki sistemin ortaq mənbə qrupu
VIP_SOURCE_CHAT_ID = int(
    os.environ.get("VIP_SOURCE_CHAT_ID", "0")
)

# VIP hədəf qrupu
VIP_TARGET_CHAT_ID = int(
    os.environ.get("VIP_TARGET_CHAT_ID", "0")
)

# MOR SADIK hədəf kanalı
MOR_TARGET_CHAT_ID = -1003232790791

PORT = int(os.environ.get("PORT", "10000"))


# ================ CLIENT =================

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


# ================ LIVE LINK =================

LIVE_PATTERN = (
    r"https?://(?:www\.)?"
    r"tiktok\.com/@[a-zA-Z0-9._]+/live/?"
    r"(?:\?[^\s]*)?"
)


def get_live_url(message):

    text = message.raw_text or ""

    # Mətn içindəki link
    match = re.search(
        LIVE_PATTERN,
        text,
        re.I
    )

    if match:
        return match.group(0)

    # Gizli linklər
    if message.entities:

        for entity in message.entities:

            url = getattr(entity, "url", None)

            if url and re.fullmatch(
                LIVE_PATTERN,
                url,
                re.I
            ):
                return url

    # Düymədəki linklər
    if message.buttons:

        for row in message.buttons:

            for button in row:

                url = getattr(button, "url", None)

                if url and re.fullmatch(
                    LIVE_PATTERN,
                    url,
                    re.I
                ):
                    return url

    return None


# ================ MOR FORMAT =================

def format_mor_message(text):

    # TikTok ID
    username = re.search(
        r"(?:TT-ID|TikTok ID|Username|User ID)"
        r"\s*[:>]\s*@?([^\s]+)",
        text,
        re.I
    )

    # BAG məlumatı
    bag = re.search(
        r"\bBAG\s*[:>]\s*(\d+\s*/\s*\d+)",
        text,
        re.I
    )

    # Vaxt
    time_data = re.search(
        r"\bTIME\s*[:>]\s*([^\n\r]+)",
        text,
        re.I
    )

    # İzləyici
    viewers = re.search(
        r"👀\s*(\d+)",
        text
    )

    # Ratio
    ratio = re.search(
        r"Ratio\s*[:>]\s*([\d.,]+)",
        text,
        re.I
    )

    # Bayraq
    flag = re.search(
        r"[\U0001F1E6-\U0001F1FF]{2}",
        text
    )

    # Rankings
    region = re.search(
        r"Rankings\s+([^\n\r•]+)",
        text,
        re.I
    )

    if not username or not bag:
        return None, None

    username = username.group(1).strip()

    bag = re.sub(
        r"\s+",
        "",
        bag.group(1)
    )

    viewers = (
        viewers.group(1)
        if viewers else "-"
    )

    ratio = (
        ratio.group(1)
        if ratio else "-"
    )

    flag = flag.group(0) if flag else ""

    region = (
        region.group(1).strip()
        if region else "-"
    )

    # Müddət və saatı ayır
    duration = "-"
    clock = "-"

    if time_data:

        time_parts = re.split(
            r"\s*-\s*",
            time_data.group(1),
            maxsplit=1
        )

        duration = time_parts[0].strip()

        if len(time_parts) > 1:
            clock = time_parts[1].strip()

    formatted = (
        "🟪 MOR SADIK — YENİ CANLI\n\n"
        f"👤 TikTok ID: {username}\n"
        f"⏳ Müddət: {duration}\n"
        f"🕒 Saat: {clock}\n"
        f"🎁 Sandıq: {bag}\n"
        f"👀 İzləyici: {viewers}\n"
        f"⚖️ Əmsal: {ratio}\n"
        f"🏅 Region: {flag} {region}\n\n"
        "⚠️ TikTok axtarış düyməsinə basaraq "
        "canlı yayımı tapın."
    )

    # ID-yə uyğun TikTok axtarış linki
    search_url = (
        "https://www.tiktok.com/search?q="
        + quote(username, safe="")
    )

    return formatted, search_url


# ================ VIP BOX =================

async def send_vip(event):

    try:

        text = event.raw_text or ""

        # Yalnız BOX mesajları
        if not re.search(
            r"\bBOX\s*:",
            text,
            re.I
        ):
            return

        live_url = get_live_url(event.message)

        # Link yoxdursa göndərmə
        if not live_url:

            print("VIP: LIVE linki yoxdur")

            return

        # Gizli linkdirsə mətnə əlavə et
        if live_url not in text:

            text += f"\n{live_url}"

        # Köhnə VIP formatını saxla
        await vip_bot.send_message(
            VIP_TARGET_CHAT_ID,
            text,
            parse_mode=None,
            link_preview=False
        )

        print("VIP BOX göndərildi")

    except Exception as e:

        print("VIP xətası:", e)


# ================ MOR SADIK BAG =================

async def send_mor(event):

    try:

        text = event.raw_text or ""

        # Yalnız BAG mesajları
        if not re.search(
            r"\bBAG\s*:",
            text,
            re.I
        ):
            return

        formatted, search_url = (
            format_mor_message(text)
        )

        if not formatted:

            print("MOR: Mesaj uyğun deyil")

            return

        await mor_bot.send_message(
            MOR_TARGET_CHAT_ID,
            formatted,
            parse_mode=None,
            buttons=[
                [
                    Button.url(
                        "🔎 TikTok-da axtar",
                        search_url
                    )
                ]
            ],
            link_preview=False
        )

        print("MOR SADIK BAG göndərildi")

    except Exception as e:

        print("MOR xətası:", e)


# ================ ORTAQ MƏNBƏ =================

@userbot.on(
    events.NewMessage(chats=VIP_SOURCE_CHAT_ID)
)
async def source_handler(event):

    text = event.raw_text or ""

    # BAG varsa MOR SADIK kanalına
    if re.search(r"\bBAG\s*:", text, re.I):

        await send_mor(event)

    # Əks halda BOX varsa VIP qrupuna
    elif re.search(r"\bBOX\s*:", text, re.I):

        await send_vip(event)

    else:

        print("Mesaj BOX və BAG deyil")


# ================ RENDER HEALTH =================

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


# ================ MONITOR =================

async def monitor():

    while True:

        try:

            if not userbot.is_connected():

                print("Userbot yenidən qoşulur")

                await userbot.connect()

            if not vip_bot.is_connected():

                print("VIP bot yenidən qoşulur")

                await vip_bot.connect()

            if not mor_bot.is_connected():

                print("MOR bot yenidən qoşulur")

                await mor_bot.connect()

        except Exception as e:

            print("Monitor xətası:", e)

        await asyncio.sleep(30)


# ================ START =================

async def main():

    await userbot.start()

    await vip_bot.start(
        bot_token=BOT_TOKEN
    )

    await mor_bot.start(
        bot_token=NEW_BOT_TOKEN
    )

    print("============================")
    print("Userbot aktivdir")
    print("VIP bot aktivdir")
    print("MOR SADIK bot aktivdir")
    print("BOX -> VIP qrupu")
    print("BAG -> MOR SADIK kanalı")
    print("Free sistemi silinib")
    print("============================")

    await asyncio.gather(
        health_server(),
        monitor(),
        userbot.run_until_disconnected()
    )


async def runner():

    while True:

        try:

            await main()

        except Exception as e:

            print("Sistem xətası:", e)

        await asyncio.sleep(10)


if __name__ == "__main__":

    asyncio.run(runner())
