import asyncio
import logging
import uuid
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor
from threading import Thread
from typing import Callable, Dict, List

logger = logging.getLogger("events")

# Dedicated background event loop for async handlers
_bg_loop = asyncio.new_event_loop()


def _run_loop():
    asyncio.set_event_loop(_bg_loop)
    _bg_loop.run_forever()


Thread(target=_run_loop, daemon=True).start()

# Thread pool for sync handlers (non-thread-sensitive work)
_executor = ThreadPoolExecutor(max_workers=8)


class EventBus:
    """Async event bus that survives sync contexts (signals/admin).

    - Async handlers run on a dedicated background loop.
    - Sync handlers run in a thread pool.
    """

    def __init__(self):
        self._handlers: Dict[str, List[Callable]] = {}

    def on(self, event_name: str, handler: Callable):
        self._handlers.setdefault(event_name, []).append(handler)
        logger.info("handler registered: %s -> %s", event_name, getattr(handler, "__name__", handler))

    def handlers(self, event_name: str) -> List[Callable]:
        return list(self._handlers.get(event_name, []))

    def dispatch(self, event_name: str, payload: dict):
        envelope = {
            "id": str(uuid.uuid4()),
            "event": event_name,
            "payload": payload,
            "timestamp": datetime.utcnow().isoformat(),
        }
        logger.info(
            "dispatching event=%s id=%s payload_keys=%s",
            event_name,
            envelope["id"],
            list(payload.keys()),
        )

        for handler in self.handlers(event_name):
            if asyncio.iscoroutinefunction(handler):
                self._schedule_async(handler, envelope)
            else:
                self._schedule_sync(handler, envelope)

    def _schedule_async(self, handler: Callable, envelope: dict):
        try:
            loop = asyncio.get_running_loop()
            loop.create_task(self._run_async(handler, envelope))
        except RuntimeError:
            # No running loop in this thread; use background loop
            _bg_loop.call_soon_threadsafe(asyncio.create_task, self._run_async(handler, envelope))

    def _schedule_sync(self, handler: Callable, envelope: dict):
        try:
            loop = asyncio.get_running_loop()
            loop.run_in_executor(None, self._run_sync, handler, envelope)
        except RuntimeError:
            _executor.submit(self._run_sync, handler, envelope)

    async def _run_async(self, handler: Callable, envelope: dict):
        try:
            await handler(envelope)
        except Exception:
            logger.exception("handler error=%s id=%s", getattr(handler, "__name__", handler), envelope["id"])

    def _run_sync(self, handler: Callable, envelope: dict):
        try:
            handler(envelope)
        except Exception:
            logger.exception("handler error=%s id=%s", getattr(handler, "__name__", handler), envelope["id"])


# Singleton bus
bus = EventBus()
