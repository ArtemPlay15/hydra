# Простой музыкальный Discord-бот (Python 3.14)

Минимальный бот с командами:
- `!join` — зайти в ваш голосовой канал;
- `!play <название или ссылка>` — добавить трек в очередь и начать воспроизведение;
- `!queue` — показать очередь;
- `!skip` — пропустить текущий трек;
- `!stop` — остановить и выйти из голосового канала.

## Требования

- Python **3.14**
- `ffmpeg` в PATH
- Discord bot token

## Запуск

```bash
cd examples/discord_music_bot
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
# заполните DISCORD_TOKEN
python bot.py
```

## Создание бота в Discord

1. Откройте <https://discord.com/developers/applications>
2. Создайте `New Application` → `Bot`
3. Включите `MESSAGE CONTENT INTENT`
4. Скопируйте токен в `.env`
5. Пригласите бота на сервер с правами:
   - `Send Messages`
   - `Connect`
   - `Speak`

## Примечания

- Поиск и поток идут через `yt-dlp`.
- Для воспроизведения используется `ffmpeg`.
- Это учебный/базовый пример без продвинутой обработки ошибок и персистентной очереди.
