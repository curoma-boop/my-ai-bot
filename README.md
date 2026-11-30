# my-ai-bot

Telegram-бот с локальной бесплатной моделью через Ollama.

## Запуск в Windows

1. Установите Python 3.10+ и убедитесь, что команда `python` доступна в PowerShell.
2. Запустите `run.bat` двойным кликом или из PowerShell:

   ```bash
   .\run.bat
   ```

   Скрипт сам создаст `.venv`, установит зависимости и создаст `.env`.

3. Установите Ollama для Windows с официального сайта: https://ollama.com/download/windows

4. Откройте PowerShell и скачайте локальную модель:

   ```powershell
   ollama pull qwen2.5:3b
   ```

5. Заполните в `.env` одну строку:

   ```env
   BOT_TOKEN=токен_telegram_бота
   ```

   Ollama работает локально на `http://localhost:11434`, API-ключ для него не нужен.

6. Повторно запустите `run.bat`. Скрипт сам найдёт Ollama, проверит модель и при необходимости скачает её.

Альтернативно можно запустить PowerShell-скрипт напрямую с обходом системной политики:

   ```bash
   powershell -ExecutionPolicy Bypass -File .\run.ps1
   ```

Ручной вариант установки зависимостей:

```powershell
python -m pip install -r requirements.txt
python main.py
```

Команда `/reset` очищает историю текущего диалога. История сохраняется в `bot_history.db` и ограничена последними 20 сообщениями на пользователя. Файл базы данных создаётся автоматически. В Telegram доступны кнопки очистки истории и справки.

Файл `.env` не нужно коммитить в Git.
