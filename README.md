<div align="center">
  <img src="./avatar.png" width="160" alt="Логотип AI-бота" />
  <h1>My AI Bot</h1>
  <p><b>Локальный AI-ассистент в Telegram</b></p>
  <p>Python · aiogram · Ollama · SQLite</p>
  <p>
    <img src="https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white" alt="Python 3.10+" />
    <img src="https://img.shields.io/badge/Telegram-Bot-26A5E4?logo=telegram&logoColor=white" alt="Telegram Bot" />
    <img src="https://img.shields.io/badge/LLM-Ollama-222222?logo=ollama&logoColor=white" alt="Ollama" />
    <img src="https://img.shields.io/badge/Storage-SQLite-003B57?logo=sqlite&logoColor=white" alt="SQLite" />
  </p>
  <p><a href="#возможности">Возможности</a> · <a href="#быстрый-запуск">Запуск</a> · <a href="#как-это-работает">Архитектура</a> · <a href="#настройка">Настройка</a></p>
</div>

---

## О проекте

My AI Bot принимает сообщения в Telegram, передаёт их языковой модели через Ollama и возвращает ответ в чат. История диалога хранится в SQLite, поэтому сохраняется после перезапуска приложения.

## Возможности

- **Локальная генерация** — модель запускается через Ollama, отдельный облачный API-ключ по умолчанию не требуется.
- **Контекст диалога** — бот учитывает последние сообщения пользователя.
- **Постоянная история** — SQLite создаётся автоматически.
- **Управление из чата** — команды и кнопки для справки и очистки истории.
- **Настраиваемый стиль** — системный промпт и обработка грубых сообщений.
- **Удобный запуск** — Windows-скрипт создаёт окружение, устанавливает зависимости и проверяет Ollama.

## Быстрый запуск

### Что понадобится

- Windows и Python 3.10+
- [Ollama для Windows](https://ollama.com/download/windows)
- Токен Telegram-бота от [@BotFather](https://t.me/BotFather)
- Интернет для Telegram, установки пакетов и загрузки модели

### 1. Подготовьте проект

Установите Python и Ollama, затем откройте PowerShell в папке проекта.

```powershell
.\run.bat
```

Скрипт подготовит окружение и при необходимости загрузит модель `qwen2.5:3b`. Если Ollama отсутствует, сначала установите её.

### 2. Укажите токен

Если файл `.env` ещё не существует, скрипт создаст его из `.env.example`. Откройте файл и заполните строку:

```dotenv
BOT_TOKEN=ваш_токен_от_BotFather
```

### 3. Запустите бота

```powershell
.\run.bat
```

Откройте бота в Telegram и отправьте `/start`.

<details>
<summary>Ручной запуск</summary>

Убедитесь, что Ollama запущена, и загрузите модель:

```powershell
ollama pull qwen2.5:3b
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Последнюю команду выполняйте только при отсутствии `.env`. Заполните `BOT_TOKEN`, затем запустите приложение.

```powershell
.\.venv\Scripts\python.exe main.py
```

</details>

## Как это работает

```mermaid
flowchart LR
    U["Пользователь"] --> T["Telegram"]
    T --> B["Бот · aiogram"]
    B <--> D[("SQLite · история")]
    B --> O["Ollama API"]
    O --> M["Qwen 2.5 · 3B"]
    M --> O
    O --> B
    B --> T
    T --> U
```

Бот собирает контекст, отправляет запрос в Ollama и сохраняет успешный ответ вместе с сообщением пользователя.

## Команды

| Команда | Действие |
| --- | --- |
| `/start` | Приветствие и клавиатура |
| `/help` | Справка по командам |
| `/reset` | Удаление истории пользователя в текущем чате |

## Настройка

Переменные задаются в файле `.env`. Обязателен только `BOT_TOKEN`.

| Переменная | По умолчанию | Назначение |
| --- | --- | --- |
| `OPENAI_BASE_URL` | `http://127.0.0.1:11434/v1` | Адрес совместимого API |
| `OPENAI_MODEL` | `qwen2.5:3b` | Название модели |
| `OPENAI_API_KEY` | `ollama` | Ключ API для клиента |
| `SYSTEM_PROMPT` | Встроенный промпт | Инструкции модели |
| `HISTORY_SIZE` | `20` | Число загружаемых сообщений |
| `MAX_CONTEXT_CHARS` | `12000` | Лимит символов истории |
| `MAX_MESSAGE_LENGTH` | `4000` | Лимит входящего текста |
| `OPENAI_TIMEOUT` | `60` | Тайм-аут запроса в секундах |
| `DATABASE_PATH` | `bot_history.db` | Путь к базе SQLite |
| `TELEGRAM_PROXY_URL` | Не задан | Прокси для Telegram |

> **Безопасность.** Храните токен в `.env` и не публикуйте его. База содержит тексты диалогов. При локальной конфигурации модель работает на вашем компьютере, а сообщения передаются через Telegram.

## Структура проекта

```text
my-ai-bot/
├── main.py           # Обработчики, история и запросы к модели
├── run.ps1           # Подготовка окружения и запуск
├── run.bat           # Запуск из Windows
├── requirements.txt  # Python-зависимости
├── .env.example      # Пример конфигурации
├── avatar.png        # Логотип
├── avatar.svg        # Векторный логотип
├── make_avatar.py    # Генерация изображения
└── README.md         # Документация
```

## Если что-то пошло не так

- **Ollama недоступна** — проверьте, запущена ли она, и доступен ли `http://127.0.0.1:11434`.
- **Модель не найдена** — выполните `ollama pull qwen2.5:3b` или проверьте `OPENAI_MODEL`.
- **Telegram отклонил токен** — проверьте `BOT_TOKEN` в `.env` и перезапустите бота.
- **Ответы медленные** — скорость зависит от оборудования и размера модели.

---

<div align="center"><sub>My AI Bot · Python × Telegram × Ollama</sub></div>
