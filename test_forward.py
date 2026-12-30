return (
        f"• TT-ID > {username}\n"
        f"•⏳TIME: {time}\n"
        f"•🎁 BOX: {box} 👀 {viewers}\n"
        f"•⚖️ Ratio: {ratio} xu 🔥 {flag}\n"
        f"{live_url}\n"
        f"•☁️Live: {live}"
    )

# ================= MESAJI GÖNDƏR =================

async def handle(event, target_id, vip=False):

    try:

        text = event.raw_text or ""

        # BAG mesajlarını göndərmə
        if re.search(r"\bBAG\s*:", text, re.I):
            print("BAG mesajı keçildi")
            return

        live_url = get_live_url(event.message)

        if vip:

            # VIP yalnız BOX mesajlarını götürür
            if not re.search(
                r"\bBOX\s*:",
                text,
                re.I
            ):
                print("VIP: BOX deyil")
                return

            # VIP yalnız orijinal linki olan mesajlar
            if not live_url:
                print("VIP: LIVE linki yoxdur")
                return

            # Link gizlidirsə və ya düymədədirsə əlavə et
            if live_url not in text:
                text += f"\n{live_url}"

            # VIP mesajını olduğu kimi saxla
            formatted = text

        else:

            # FREE köhnə format sistemi
            formatted = format_message(
                text,
                live_url
            )

            if not formatted:
                print("Free: mesaj uyğun deyil")
                return

        await bot.send_message(
            target_id,
            formatted,
            link_preview=False
        )

        if vip:
            print("VIP mesajı göndərildi")
        else:
            print("Free mesajı göndərildi")

        print("Target:", target_id)

    except Exception as e:

        print("Göndərmə xətası:", str(e))

# ================= FREE =================

@userbot.on(
    events.NewMessage(chats=EXTRA_SOURCE_CHAT_ID)
)
async def normal_handler(event):

    await handle(
        event,
        TARGET_CHAT_ID,
        vip=False
    )

# ================= VIP =================

@userbot.on(
    events.NewMessage(chats=VIP_SOURCE_CHAT_ID)
)
async def vip_handler(event):

    await handle(
        event,
        VIP_TARGET_CHAT_ID,
        vip=True
    )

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

    print("============================")
    print("Userbot aktivdir")
    print("Bot aktivdir")
    print("Free sistem aktivdir")
    print("VIP sistem aktivdir")
    print("VIP link filtri aktivdir")
    print("============================")

    await asyncio.gather(
        health_server(),
        monitor(),
        userbot.run_until_disconnected()
    )

if name == "main":

    while True:

        try:

            asyncio.run(main())

        except Exception as e:

            print("Sistem xətası:", e)

import time
            time.sleep(10)
