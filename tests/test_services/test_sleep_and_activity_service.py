"""Тесты SleepService и ActivityService."""

from datetime import datetime, timedelta

import pytest

from src.services.activity_service import ActivityService
from src.services.sleep_service import SleepService


class TestSleepServiceValidation:
    """Тесты валидации сна."""

    def test_record_sleep_valid(self, sleep_repo):
        service = SleepService(sleep_repo)
        bedtime = datetime.now() - timedelta(hours=8)
        wake_time = datetime.now()

        result = service.record_sleep(bedtime, wake_time)

        assert result.duration_hours == pytest.approx(8.0, abs=0.1)
        assert result.sleep_date == datetime.now().date()

    def test_sleep_wake_before_bedtime(self, sleep_repo):
        service = SleepService(sleep_repo)
        bedtime = datetime.now()
        wake_time = bedtime - timedelta(hours=1)

        with pytest.raises(ValueError, match="позже"):
            service.record_sleep(bedtime, wake_time)

    def test_sleep_too_short(self, sleep_repo):
        service = SleepService(sleep_repo)
        bedtime = datetime.now() - timedelta(minutes=30)
        wake_time = datetime.now()

        with pytest.raises(ValueError, match="меньше 1 часа"):
            service.record_sleep(bedtime, wake_time)

    def test_sleep_too_long(self, sleep_repo):
        service = SleepService(sleep_repo)
        bedtime = datetime.now() - timedelta(hours=25)
        wake_time = datetime.now()

        with pytest.raises(ValueError, match="больше 24 часов"):
            service.record_sleep(bedtime, wake_time)


class TestActivityServiceValidation:
    """Тесты валидации активности."""

    def test_record_activity_valid(self, activity_repo):
        service = ActivityService(activity_repo)

        result = service.record_activity("бег", 30)

        assert result.activity_type == "бег"
        assert result.duration_minutes == 30

    def test_activity_empty_type(self, activity_repo):
        service = ActivityService(activity_repo)

        with pytest.raises(ValueError, match="тип активности"):
            service.record_activity("", 30)

    def test_activity_zero_duration(self, activity_repo):
        service = ActivityService(activity_repo)

        with pytest.raises(ValueError, match="больше 0"):
            service.record_activity("бег", 0)

    def test_activity_too_long(self, activity_repo):
        service = ActivityService(activity_repo)

        with pytest.raises(ValueError, match="1440"):
            service.record_activity("бег", 1441)

    def test_activity_type_lowercased(self, activity_repo):
        service = ActivityService(activity_repo)

        result = service.record_activity("Бег", 30)

        assert result.activity_type == "бег"
