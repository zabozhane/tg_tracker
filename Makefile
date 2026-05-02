.PHONY: build up down logs clean test lint restart

build:
	docker compose build

up:
	docker compose up -d

down:
	docker compose down

logs:
	docker compose logs -f --tail=100

clean:
	docker compose down --rmi local --volumes --remove-orphans

test:
	pytest tests/ -v --tb=short

lint:
	ruff check src/ && ruff format --check src/ && mypy src/

restart:
	docker compose restart

health:
	docker inspect --format='{{.State.Health.Status}}' tg-tracker

status:
	docker compose ps
	docker compose images

# Production deployment
deploy:
	docker compose pull
	docker compose build --no-cache
	docker compose up -d
	docker compose ps

backup:
	docker run --rm -v bot_data:/data -v $$PWD:/backup alpine tar czf /backup/bot-backup-$$$(date +%Y%m%d_%H%M%S).tar.gz -C /data .
