from collections import defaultdict, deque
from time import time
from fastapi import Request, HTTPException

# Demonstration-only process memory limiter. Use Redis or an API gateway in production.
_events = defaultdict(deque)
WINDOW_SECONDS = 60
MAX_REQUESTS = 10


def limit_auth_requests(request: Request):
    ip = request.client.host if request.client else "unknown"
    now = time()
    events = _events[ip]
    while events and now - events[0] > WINDOW_SECONDS:
        events.popleft()
    if len(events) >= MAX_REQUESTS:
        raise HTTPException(status_code=429, detail="Too many authentication attempts. Try again later.")
    events.append(now)
