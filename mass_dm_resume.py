import os
import asyncio
from datetime import datetime, timedelta, timezone
from telethon import TelegramClient, errors
from dotenv import load_dotenv

# Загружаем переменные окружения из .env файла
load_dotenv()

# ---------- НАСТРОЙКИ ----------

# Данные приложения из my.telegram.org (загружаются из переменных окружения)
API_ID = int(os.getenv("API_ID", 0))
API_HASH = os.getenv("API_HASH", "")

if not API_ID or not API_HASH:
    raise ValueError("API_ID и API_HASH не установлены. Заполни файл .env!")

# Имя файла сессии Telethon (будет сохраняться в папке sessions/)
SESSION_NAME = os.getenv("SESSION_NAME", "sessions/mass_dm_session_1")

# Файлы с путями к новым папкам
RECIPIENTS_FILE = "tele_ids.txt"  # список получателей
MESSAGE_FILE = "messages/default.txt"  # текст сообщения
PDF_PATH = "pdfs/default.pdf"  # путь к pdf резюме
STICKER_FILE_ID = (
    ""  # file_id стикера из Telegram, например "CAACAgIAAxkBA..."
)

# Задержка между сообщениями в секундах
DELAY_BETWEEN = 0

# Через сколько секунд от текущего момента ставить сообщение в отложенные
# Если нужно сразу в отложенные на 5 минут, поставь 300 и т.д.
SCHEDULE_DELAY_SECONDS = 300

# Дополнительный сдвиг для каждого следующего сообщения, чтобы они не шли в одну секунду
SCHEDULE_SPREAD_SECONDS = 5
# За сколько секунд до текстового сообщения отправлять приветственный стикер
STICKER_LEAD_SECONDS = 5


async def send_mass_dm():
    # Проверяем наличие файлов
    if not os.path.isfile(RECIPIENTS_FILE):
        print(f"Не найден файл получателей {RECIPIENTS_FILE}")
        return

    if not os.path.isfile(MESSAGE_FILE):
        print(f"Не найден файл с текстом сообщения {MESSAGE_FILE}")
        return

    if not os.path.isfile(PDF_PATH):
        print(f"Предупреждение  файл {PDF_PATH} не найден  отправим только текст")
        pdf_exists = False
    else:
        pdf_exists = True

    # Читаем текст сообщения
    with open(MESSAGE_FILE, "r", encoding="utf8") as f:
        message_text = f.read().strip()

    if not message_text:
        print("Файл message.txt пустой  нечего отправлять")
        return

    # Читаем список получателей
    with open(RECIPIENTS_FILE, "r", encoding="utf8") as f:
        raw_lines = f.readlines()

    recipients = []
    for line in raw_lines:
        line = line.strip()
        if not line:
            continue
        if line.startswith("#"):
            continue  # можно комментировать строки через #
        recipients.append(line)

    if not recipients:
        print("Список получателей пуст  проверь файл tele_ids.txt")
        return

    print(f"Найдено получателей  {len(recipients)}")

    client = TelegramClient(SESSION_NAME, API_ID, API_HASH)

    # Первый запуск попросит ввести номер и код из Телеграма
    async with client:
        for index, user in enumerate(recipients, start=1):
            try:
                schedule_time = datetime.now(timezone.utc) + timedelta(
                    seconds=SCHEDULE_DELAY_SECONDS + (index - 1) * SCHEDULE_SPREAD_SECONDS
                )

                # Сначала ставим в отложенные приветственный стикер
                if STICKER_FILE_ID:
                    sticker_schedule_time = schedule_time - timedelta(
                        seconds=STICKER_LEAD_SECONDS
                    )
                    # Если время уже прошло, отправляем без отложки, чтобы не было ошибки
                    if sticker_schedule_time <= datetime.now(timezone.utc):
                        sticker_schedule_time = None
                    try:
                        await client.send_file(
                            user,
                            STICKER_FILE_ID,
                            schedule=sticker_schedule_time,
                        )
                    except Exception as e:
                        print(
                            f"[{index}/{len(recipients)}] Не удалось отправить стикер {user}  {e}"
                        )

                if pdf_exists:
                    # Отправляем файл с подписью
                    await client.send_file(
                        user,
                        PDF_PATH,
                        caption=message_text,
                        schedule=schedule_time,
                    )
                else:
                    # Отправляем только текст
                    await client.send_message(
                        user,
                        message_text,
                        schedule=schedule_time,
                    )

                print(
                    f"[{index}/{len(recipients)}] Поставлено в отложенные {user} "
                    f"на {schedule_time.isoformat()}"
                )

            except errors.FloodWaitError as e:
                # Телеграм сказал подождать
                wait_seconds = int(getattr(e, "seconds", 60)) + 5
                print(
                    f"FloodWaitError для {user}  ждем {wait_seconds} секунд и продолжаем"
                )
                await asyncio.sleep(wait_seconds)

            except Exception as e:
                # Ошибка только для одного пользователя  остальные пойдут дальше
                print(f"Ошибка при отправке {user}  {e}")

            # Пауза между отправками чтобы меньше быть похожим на спамбота
            await asyncio.sleep(DELAY_BETWEEN)


if __name__ == "__main__":
    asyncio.run(send_mass_dm())
