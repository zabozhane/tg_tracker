# Деплой на VPS

## Предварительные требования

- VPS с Ubuntu 20.04+ или Debian 11+
- Docker + Docker Compose (устанавливаются автоматически)

## Быстрый деплой

### 1. Подготовить проект

```bash
# Убедиться что .env в gitignore
# Закоммитить всё кроме .env
git add -A
git commit -m "production ready"
git push
```

### 2. Подключиться к VPS

```bash
ssh user@your-vps-ip
```

### 3. Установить Docker (если ещё нет)

```bash
curl -fsSL https://get.docker.com | sh
sudo usermod -aG docker $USER
# Перелогиниться: exit && ssh user@your-vps-ip
```

### 4. Запустить бота

```bash
# Вариант A — через git
git clone <repo-url> ~/tg_tracker
cd ~/tg_tracker

# Вариант B — через rsync (с локальной машины)
rsync -avz --exclude='.venv' --exclude='.git' --exclude='*.db' \
  ~/Documents/my_projects/tg_tracker/ user@your-vps:~/tg_tracker/
```

### 5. Настроить .env

```bash
cd ~/tg_tracker
cp .env.example .env
nano .env
# Вставить реальные TELEGRAM_BOT_TOKEN и OPENAI_API_KEY
```

### 6. Запустить

```bash
# Через Makefile
make build && make up

# Или напрямую
docker compose up -d --build
```

### 7. Проверить

```bash
# Статус
docker compose ps

# Логи
docker compose logs -f

# Health check
docker inspect --format='{{.State.Health.Status}}' tg-tracker

# Должен показать "healthy" через ~30 секунд
```

## Управление

```bash
make logs        # Просмотр логов
make restart     # Перезапуск
make down        # Остановка
make health      # Проверка health check
make backup      # Бэкап БД
```

## Обновление

```bash
cd ~/tg_tracker
git pull
make deploy      # Пересборка + перезапуск
docker compose logs -f  # Проверка
```

## Бэкап

```bash
# Бэкап БД
docker run --rm -v tg_tracker_bot_data:/data -v $PWD:/backup \
  alpine tar czf /backup/backup-$(date +%Y%m%d).tar.gz -C /data .

# Восстановление
docker run --rm -v tg_tracker_bot_data:/data -v $PWD:/backup \
  alpine tar xzf /backup/backup-20260502.tar.gz -C /data
```

## Мониторинг

```bash
# Использование ресурсов
docker stats tg-tracker

# Логи за последний час
docker compose logs --since 1h

# Последние 100 строк
docker compose logs --tail=100
```

## Troubleshooting

### Бот не запускается

```bash
# Проверить логи
docker compose logs bot

# Проверить .env
docker compose config

# Перезапустить
docker compose down && docker compose up -d
```

### БД повреждена

```bash
# Остановить бота
docker compose down

# Удалить БД
docker volume rm tg_tracker_bot_data

# Запустить заново
docker compose up -d
```

### Нет места на диске

```bash
# Очистить старые образы
docker system prune -af

# Проверить размер
docker system df
```
