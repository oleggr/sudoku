# Судоку (веб, MVP)

Локальное веб-приложение: React (Vite) + FastAPI (Python 3). Классическое поле 9×9, четыре уровня сложности, вход по логину без пароля (сессия cookie), подсказки (до 3 за партию), черновые пометки в клетках (только на клиенте), секундомер, до трёх ошибок за игру. Очки за **завершённую** партию считает сервер; таблица лидеров — топ‑5 по сумме очков за последние 7 дней. Светлая и тёмная тема переключаются вручную и сохраняются в `localStorage`.

## Структура

- `backend/` - FastAPI, SQLite (`sudoku.db` при первом запуске), OpenAPI: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
- `frontend/` - React, прокси `/api` → бэкенд в режиме разработки
- `compose.yaml` — **Podman Compose** / Docker Compose: сборка образов и совместный запуск

## Podman Compose (контейнеры)

Из корня репозитория:

```bash
podman compose up --build
```

Если Podman пишет, что выполняет **внешний** `docker-compose` из старого Python и **не находит конфиг** — у вас подхватывается legacy `docker-compose` v1, который ищет только `docker-compose.yml` / `docker-compose.yaml`. В репозитории добавлен **`docker-compose.yaml`** (тот же состав, что и `compose.yaml`). Лучше убрать древний `docker-compose` из `PATH` или поставить актуальный Podman Compose, чтобы использовался встроенный провайдер.

Если после сборки образов появляется **`TypeError: create_task() got an unexpected keyword argument 'name'`** и в логе фигурирует **`.../Python.framework/Versions/3.7/bin/podman-compose`** — удалите этот пакет (`python3.7 -m pip uninstall podman-compose`) и **не держите** `.../Versions/3.7/bin` в `PATH` раньше, чем `/opt/homebrew/bin` и `/opt/podman/bin`. Иначе Podman снова вызовет сломанный внешний провайдер вместо встроенного `podman compose`.

- Интерфейс: [http://localhost:8080](http://localhost:8080) (порт задаётся переменной `FRONTEND_PORT`, по умолчанию `8080`)
- API и Swagger: [http://localhost:8000/docs](http://localhost:8000/docs)

Nginx во фронтенд-контейнере отдаёт статику Vite и проксирует `/api` на сервис `backend`. База SQLite хранится в томе `sudoku-db` (`/data/sudoku.db` в контейнере бэкенда).

Переменные окружения при запуске (опционально):

- `SESSION_SECRET` — секрет подписи cookie (в compose задан запасной дефолт, в проде задайте свой)
- `FRONTEND_PORT` — порт хоста для веб-интерфейса (по умолчанию `8080`)

Остановка: `podman compose down` (данные БД в томе сохраняются; удалить том: `podman compose down -v`).

После правок **фронтенда** в контейнерах пересоберите образ фронта и **пересоздайте** контейнер, иначе можно остаться на старом слое или старом `index.html` в кэше браузера:

```bash
podman compose build --no-cache frontend
podman compose up --force-recreate frontend
```

В образе nginx для `index.html` отключён агрессивный кэш; при проблемах сделайте в браузере жёсткое обновление (`Cmd+Shift+R`) или откройте в приватном окне.

### macOS Apple Silicon (M1/M2/M3 и др.): рекомендуемая настройка

1. **Только нативный arm64** — терминал без Rosetta (`uname -m` → `arm64`). Homebrew обычно в `/opt/homebrew`. Проверка: `file "$(which podman)"` — должно быть **`Mach-O 64-bit executable arm64`**. Если видите **`x86_64`** и путь **`/usr/local/bin/podman`**, это старая/Intel-сборка: удалите её (`brew uninstall podman` из того brew, что в `/usr/local`), поставьте Podman из **/opt/homebrew** (`/opt/homebrew/bin/brew install podman`) и в `~/.zprofile` / `~/.zshrc` поставьте **`export PATH="/opt/homebrew/bin:$PATH"`** раньше, чем `/usr/local/bin`, затем откройте новый терминал и снова проверьте `which podman` и `file`.
2. **Установка** — проще всего [Podman Desktop](https://podman-desktop.io/) (в комплекте CLI) или `brew install podman`. Обновления: свежий Podman снижает шанс багов vfkit/krunkit.
3. **Провайдер машины** — для обычной разработки **ничего не прописывайте** в `~/.config/containers/containers.conf`: пусть будет **дефолт (vfkit)**. Секцию `[machine]` с `provider = "libkrun"` / `applehv` лучше не трогать, пока явно не нужен libkrun (GPU в VM и т.д.). Если файл уже «сломан» чужими инструкциями — удалите или закомментируйте `[machine]` целиком.
4. **Машина**: `podman machine init` (один раз) → `podman machine start`. После перезагрузки Mac снова `podman machine start`.
5. **Проект**: `podman compose up --build` из **корня** репозитория (рядом с `compose.yaml`).

Опционально: `podman machine set --cpus 4 --memory 4096` (или через UI Podman Desktop) — если не хватает ресурсов при сборке образов.

### macOS: «Cannot connect to Podman» / `connection refused` на сокете

На macOS контейнеры идут через **Podman Machine**. Если VM не запущена, `podman compose` не подключится к демону:

```bash
podman machine init    # только при первой настройке
podman machine start
```

Затем снова `podman compose up --build` из **корня репозитория** (рядом с `compose.yaml`).

### macOS: `vfkit exited unexpectedly with exit code 1`

Так Podman сообщает, что **не удалось поднять виртуальную машину** (vfkit / Apple Virtualization). Частые причины и шаги:

1. **Неверная архитектура Homebrew (Rosetta)** — на Apple Silicon должны быть нативные `arm64` сборки Podman и vfkit, не x86_64 под Rosetta. Проверка: `brew config` (поле про Rosetta), `file $(which podman)`. При необходимости переустановите Homebrew/Podman **без** запуска терминала под Rosetta, либо поставьте [Podman Desktop / установщик с релизов](https://github.com/containers/podman/releases) под свою архитектуру.
2. **Сброс машины**: `podman machine stop` → `podman machine rm -f` → `podman machine init` → `podman machine start`, либо `podman machine reset` (см. `podman machine reset --help`).
3. **Конфликт с другой виртуализацией** — временно закройте Docker Desktop, другие гипервизоры и повторите `podman machine start`.
4. **Диагностика**: `podman --log-level=debug machine start` — в выводе часто видна точная причина.

Если проблема не уходит, тот же `compose.yaml` можно запускать через **Docker Desktop**: `docker compose up --build` из корня репозитория.

### macOS: «problem finding the krunkit binary»

**krunkit** — вспомогательная программа для провайдера **libkrun** (ещё один способ поднять Podman Machine на Mac, рядом с **vfkit**). Сообщение в UI значит: выбран или подразумевается режим с **libkrun**, но бинарник **не установлен** или не в `PATH`.

**Варианты:**

1. Установить **krunkit** через Homebrew (как в [документации libkrun](https://blog.podman.io/2024/07/podman-and-libkrun/)):
   ```bash
   brew tap slp/krunkit
   brew install krunkit
   ```
2. Поставить **Podman с официального `.pkg` / Podman Desktop** с [релизов](https://github.com/containers/podman/releases): в свежих версиях krunkit часто **входит в состав** установщика (см. примечания к вашей версии).
3. Если **libkrun не нужен** (не нужен GPU в VM и т.п.), на **Apple Silicon** обычно используют **vfkit** по умолчанию: в `~/.config/containers/containers.conf` не задавайте `provider = "libkrun"` (или удалите секцию `[machine]`), затем пересоздайте машину. Проверка: `podman info`.

### macOS Intel: `libkrun is not supported ... revert to the applehv provider`

На **Intel Mac** провайдер **libkrun** недоступен. В `~/.config/containers/containers.conf` задайте:

```ini
[machine]
provider = "applehv"
```

(или удалите `provider = "libkrun"`, если он был добавлен вручную — тогда Podman выберет поддерживаемый вариант для Intel.) После смены провайдера пересоздайте машину: `podman machine stop` → `podman machine rm -f` → `podman machine init` → `podman machine start`, затем снова `podman compose up --build` из **корня** репозитория.

## Бэкенд

Требуется **Python 3.9+**.

```bash
cd backend
python3 -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Переменные окружения (опционально, см. `app/config.py`):

- `DATABASE_URL` — по умолчанию `sqlite:///./sudoku.db`
- `SESSION_SECRET` — секрет подписи cookie сессии
- `CORS_ORIGINS` — список через запятую для фронта (по умолчанию `http://127.0.0.1:5173,http://localhost:5173`)

Тесты (unit, только бэкенд):

```bash
cd backend
source venv/bin/activate
pytest
```

## Фронтенд

Требуется **Node.js** и npm.

```bash
cd frontend
npm install
npm run dev
```

Откройте в браузере адрес, который выведет Vite (обычно `http://127.0.0.1:5173`). Запросы к `/api` проксируются на `http://127.0.0.1:8000`, cookie сессии остаются на том же origin, что и UI.

## Генерация досок

Полная доска строится случайным DFS с правилами судоку. Затем снимаются цифры с проверкой **единственности решения** (подсчёт решений до 2). Целевое число подсказок задаётся диапазоном для уровня (`easy` / `medium` / `hard` / `expert`), см. `backend/app/sudoku/gen.py`.

## Очки

Формула в `backend/app/services/scoring.py`: база по сложности минус штрафы за время (шаг 30 с), ошибки и использованные подсказки, с нижним порогом.
