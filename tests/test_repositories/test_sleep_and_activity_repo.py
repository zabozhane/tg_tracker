"""Тесты SleepRepository и ActivityRepository."""

import pytest

from datetime import datetime, timedelta

from src.models.health import SleepRecord


class TestSleepRepository:
    """Тесты репозитория сна."""

    def test_create_sleep_record(self, sleep_repo):
        bedtime = datetime.now() - timedelta(hours=8)
        wake_time = datetime.now()

        record = sleep_repo.create(
            bedtime=bedtime,
            wake_time=wake_time,
        )

        assert record.id is not None
        assert record.duration_hours == pytest.approx(8.0, abs=0.1)

    def test_get_last_n_returns_ordered(self, sleep_repo):
        now = datetime.now()
        sleep_repo.create(bedtime=now - timedelta(hours=24), wake_time=now - timedelta(hours=16))
        sleep_repo.create(bedtime=now - timedelta(hours=8), wake_time=now)

        last = sleep_repo.get_last_n(1)

        assert len(last) == 1
        assert last[0].wake_time == now

    def test_average_sleep_7d(self, sleep_repo):
        now = datetime.now()
        sleep_repo.create(bedtime=now - timedelta(hours=24), wake_time=now - timedelta(hours=16))
        sleep_repo.create(bedtime=now - timedelta(hours=8), wake_time=now - timedelta(hours=1))

        avg = sleep_repo.get_average_sleep_7d()

        assert avg == 7.5


class TestActivityRepository:
    """Тесты репозитория активности."""

    def test_create_activity(self, activity_repo):
        record = activity_repo.create(
            activity_type="бег",
            duration_minutes=30,
        )

        assert record.id is not None
        assert record.activity_type == "бег"
        assert record.duration_minutes == 30

    def test_total_activity_7d(self, activity_repo):
        activity_repo.create(activity_type="бег", duration_minutes=30)
        activity_repo.create(activity_type="ходьба", duration_minutes=45)

        total = activity_repo.get_total_activity_7d()

        assert total == 75

    def test_get_last_n(self, activity_repo):
        activity_repo.create(activity_type="A", duration_minutes=10)
        activity_repo.create(activity_type="B", duration_minutes=20)

        last = activity_repo.get_last_n(1)

        assert len(last) == 1
        assert last[0].activity_type == "B"
