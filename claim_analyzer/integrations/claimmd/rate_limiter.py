import threading
import time
from collections import deque


class RateLimiter:
    """Thread-safe sliding window rate limiter."""

    def __init__(self, max_requests: int, window_seconds: int):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._timestamps: deque[float] = deque()
        self._lock = threading.Lock()

    def acquire(self) -> None:
        with self._lock:
            now = time.monotonic()
            while self._timestamps and self._timestamps[0] < now - self.window_seconds:
                self._timestamps.popleft()

            if len(self._timestamps) >= self.max_requests:
                sleep_until = self._timestamps[0] + self.window_seconds
                sleep_time = sleep_until - now
                if sleep_time > 0:
                    time.sleep(sleep_time)

            self._timestamps.append(time.monotonic())
