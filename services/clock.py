from datetime import datetime, timedelta, timezone


class SystemClock:
    def now(self):
        return datetime.now(timezone.utc)


class FakeClock:
    def __init__(self, current_time):
        if current_time.tzinfo is None:
            raise ValueError('Clock must be timezone-aware')
        self.current_time = current_time

    def now(self):
        return self.current_time

    def advance(self, seconds):
        self.current_time += timedelta(seconds=seconds)


def timestamp(clock):
    value = clock.now()
    if value.tzinfo is None:
        raise ValueError('Clock must be timezone-aware')
    elapsed = value.astimezone(timezone.utc) - \
        datetime(1970, 1, 1, tzinfo=timezone.utc)
    return (elapsed.days * 86_400 + elapsed.seconds) * \
        1_000_000 + elapsed.microseconds
