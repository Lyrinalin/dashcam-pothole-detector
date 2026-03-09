# Alembic — Database Migrations

Для управления миграциями БД используется Alembic.

## Инициализация

```bash
cd backend
alembic init alembic
```

## Конфигурация

В `alembic.ini` установите:
```ini
sqlalchemy.url = postgresql://admin:changeme@localhost:5432/road_monitor
```

Или используйте env переменные в `alembic/env.py`:
```python
from app.config import get_settings
config.set_main_option("sqlalchemy.url", get_settings().DATABASE_URL_SYNC)
```

## Создание миграции

```bash
alembic revision --autogenerate -m "initial tables"
```

## Применение миграций

```bash
alembic upgrade head
```

## Откат

```bash
alembic downgrade -1
```

> **Примечание:** В текущей версии MVP таблицы создаются автоматически при старте приложения через `Base.metadata.create_all()` в `app/main.py`. Alembic рекомендуется для продакшн-среды.
