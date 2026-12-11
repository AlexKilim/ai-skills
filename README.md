# AI Skills

Коллекция навыков (skills) для Claude.

## Навыки

| Навык | Описание |
|---|---|
| [close-session](close-session/SKILL.md) | Завершение сессии разработки. Агент проверяет критерии готовности, обновляет документацию, коммитит готовую работу и закрывает выполненный тикет. Для продолжения оставляет локальную сводку. |
| [feature-delivery](feature-delivery/SKILL.md) | Проектный слой вокруг цепочки Мэтта Покока (`/grill-with-docs`, `/to-spec`, `/to-tickets`, `/implement-spec`): подсказка следующей команды, выбор моделей для субагентов, проверка каждой задачи для ручного тестирования и слияние в основную ветку с одобрения пользователя. |
| [modern-cpp-style](modern-cpp-style/SKILL.md) | Генерация и ревью кода на Modern C++ (C++17/20/23): `{}`-инициализация, `const`/`constexpr` по умолчанию, `static_assert`, `enum class` с унарным `operator+`, snake_case для функций, `_` в конце имён приватных членов, STL-алгоритмы и ranges вместо сырых циклов, RAII, `explicit`-конструкторы. |
| [file-edit](file-edit/SKILL.md) | Безопасная правка файлов пользователя, особенно на подключённом компьютере через stage/commit: свежая копия перед каждой правкой, побайтовые замены с сохранением кодировки (CP1251) и CRLF, коммит из уникального пути, обязательная проверка записи перед отчётом, проверка концов строк перед коммитом и при приёмке работы субагента. |
| [gitea](gitea/SKILL.md) | Настройка трекера Gitea для разных проектов: публикация спецификаций, чтение и обновление задач, метки triage, авторизация через сохранённые учётные данные Git или токен и проверка результата операций API. |
| [gui-development](gui-development/SKILL.md) | Компактный интерфейс, подсказки и кнопки для взаимоисключающих действий. |
| [qt-widgets-development](qt-widgets-development/SKILL.md) | Применение общих виджетов, палитры и значков в Qt 6 Widgets. |
| [skill-maintenance](skill-maintenance/SKILL.md) | Предложения по улучшению навыков и общей библиотеки по результатам разработки, с подтверждением перед изменением. |

[Предпочитаемые скиллы по задачам](skill-maintenance/references/preferred-skills.md)

## Установка

Для Codex скопируйте каталог `close-session` в `~/.codex/skills/` и вызовите `$close-session` в новой сессии.

Чтобы при старте Codex и Claude Code находили сводки текущего worktree, запустите из постоянного клона этого репозитория `python close-session/scripts/install_session_start.py` (Python 3.9+ и Git). Установщик регистрирует путь к этому клону и интерпретатору в пользовательских настройках обоих агентов. После переноса клона повторите установку. Для Codex откройте `/hooks` и подтвердите новый обработчик SessionStart. Хук сообщает пути к подходящим заметкам при старте или возобновлении сессии, а также заметки других worktree этого клона и локальные ветки, не влитые в ветку по умолчанию.

**Claude.ai / приложение Claude:** скачайте готовый архив из [`dist/`](dist/) (например, `modern-cpp-style.skill`) и загрузите его в разделе навыков (Skills) в настройках Claude.

**Claude Code (плагин, с автообновлением):**

```bash
claude plugin marketplace add https://github.com/AlexKilim/ai-skills.git
claude plugin install alexkilim-skills@alexkilim-skills
```

Затем включите автообновление в `/plugin` → Marketplaces. Для приватного репозитория задайте `GITHUB_TOKEN`.

**Claude Code (вручную):** скопируйте папку навыка в `~/.claude/skills/` (для всех проектов) или в `.claude/skills/` конкретного проекта:

```bash
git clone https://github.com/AlexKilim/ai-skills.git
cp -r ai-skills/modern-cpp-style ~/.claude/skills/
```

При установке `qt-widgets-development` из архива или вручную установите также `gui-development`.

## Структура

```
ai-skills/
├── README.md
├── dist/                      # packaged .skill archives
└── <skill-name>/
    ├── SKILL.md               # frontmatter (name, description) + instructions
    └── references/            # supporting files loaded on demand
```

## Добавление нового навыка

1. Создайте папку `<skill-name>/` с файлом `SKILL.md`.
2. Добавьте путь навыка в `skills` файла `.claude-plugin/marketplace.json`.
3. Добавьте строку в таблицу выше.
4. Пересоберите архивы: `python scripts/build_dist.py`. Перед коммитом `python scripts/build_dist.py --check` сообщает об архивах, отличающихся от исходников.
