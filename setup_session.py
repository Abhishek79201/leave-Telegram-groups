"""
One-time setup: logs into Telegram and prints a session string.
Copy the output into your .env as TELEGRAM_SESSION=...
"""
import asyncio
from telethon import TelegramClient
from telethon.sessions import StringSession
from config import API_ID, API_HASH


async def main():
    if not API_ID or not API_HASH:
        print("ERROR: Set TELEGRAM_API_ID and TELEGRAM_API_HASH in .env first.")
        return

    client = TelegramClient(StringSession(), int(API_ID), API_HASH)
    await client.start()

    session_string = client.session.save()
    await client.disconnect()

    print("\n===== COPY THIS INTO YOUR .env FILE =====")
    print(f"TELEGRAM_SESSION={session_string}")
    print("==========================================\n")


if __name__ == "__main__":
    asyncio.run(main())
