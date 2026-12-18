"""In-memory response cache and per-IP rate limiter (Week 10)."""
import time
from collections import OrderedDict, defaultdict, deque


class TTLCache:
    """Keeps up to max_size answers for ttl seconds; the oldest one is dropped first."""

    def __init__(self, ttl=600, max_size=1000):
        self.ttl = ttl
        self.max_size = max_size
        self.data = OrderedDict()     # key -> (time saved, value)
        self.hits = 0
        self.misses = 0

    def get(self, key):
        item = self.data.get(key)
        if item is None or time.time() - item[0] > self.ttl:
            self.data.pop(key, None)
            self.misses += 1
            return None
        self.data.move_to_end(key)    # recently used -> keep longer
        self.hits += 1
        return item[1]

    def set(self, key, value):
        self.data[key] = (time.time(), value)
        self.data.move_to_end(key)
        while len(self.data) > self.max_size:
            self.data.popitem(last=False)

    def clear(self):
        self.data.clear()
        self.hits = self.misses = 0


class RateLimiter:
    """Allows at most max_requests per client in any window of `window` seconds."""

    def __init__(self, max_requests=10, window=1.0):
        self.max_requests = max_requests
        self.window = window
        self.requests = defaultdict(deque)   # client -> times of recent requests

    def allow(self, client, now=None):
        now = time.time() if now is None else now
        q = self.requests[client]
        while q and now - q[0] >= self.window:
            q.popleft()                       # forget requests outside the window
        if len(q) >= self.max_requests:
            return False
        q.append(now)
        return True
