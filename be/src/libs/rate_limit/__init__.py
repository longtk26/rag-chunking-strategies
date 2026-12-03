"""Rate limiting with slowapi, keyed by client IP.

Every route gets config.rate_limit_default. Heavy routes add:

    @router.post("")
    @limiter.limit(config.rate_limit_heavy)
    async def start(request: Request, ...): ...

(slowapi needs the `request: Request` parameter on limited routes.)
"""

from slowapi import Limiter
from slowapi.util import get_remote_address

from src.configs import config

limiter = Limiter(key_func=get_remote_address, default_limits=[config.rate_limit_default])

__all__ = ["limiter"]
