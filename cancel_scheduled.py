import asyncio
import os
from dotenv import load_dotenv

from telethon import TelegramClient, errors, functions

# Загружаем переменные окружения из .env файла
load_dotenv()

# ---------- НАСТРОЙКИ ----------
# Используем значения из файла .env
API_ID = int(os.getenv("API_ID", 0))
API_HASH = os.getenv("API_HASH", "")

if not API_ID or not API_HASH:
    raise ValueError("API_ID и API_HASH не установлены. Заполни файл .env!")

SESSION_NAME = os.getenv("SESSION_NAME", "sessions/mass_dm_session_1")
RECIPIENTS_FILE = "tele_ids.txt"


async def cancel_all_scheduled():
    if not os.path.isfile(RECIPIENTS_FILE):
        print(f"Не найден файл получателей {RECIPIENTS_FILE}")
        return

    # Собираем список получателей так же, как в основном скрипте
    with open(RECIPIENTS_FILE, "r", encoding="utf8") as f:
        raw_lines = f.readlines()

    recipients = []
    for line in raw_lines:
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        recipients.append(line)

    if not recipients:
        print("Список получателей пуст  отменять нечего")
        return

    client = TelegramClient(SESSION_NAME, API_ID, API_HASH)

    async with client:
        for user in recipients:
            try:
                res = await client(
                    functions.messages.GetScheduledHistoryRequest(
                        peer=user,
                        hash=0,
                    )
                )

                messages = res.messages
                if not messages:
                    print(f"{user}: отложенных сообщений не найдено")
                    continue

                ids = [m.id for m in messages]
                await client(
                    functions.messages.DeleteScheduledMessagesRequest(
                        peer=user,
                        id=ids,
                    )
                )
                if ids:
                    print(f"{user}: отменено отложенных {len(ids)}")
                else:
                    print(f"{user}: отложенных сообщений не найдено")

            except errors.FloodWaitError as e:
                wait_seconds = int(getattr(e, "seconds", 60)) + 5
                print(
                    f"FloodWaitError для {user}  ждем {wait_seconds} секунд и продолжаем"
                )
                await asyncio.sleep(wait_seconds)

            except Exception as e:
                print(f"Не удалось отменить для {user}: {e}")


if __name__ == "__main__":
    import asyncio

    asyncio.run(cancel_all_scheduled())
