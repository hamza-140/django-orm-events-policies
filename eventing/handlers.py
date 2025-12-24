import asyncio
import logging
from asgiref.sync import sync_to_async
from .models import AuditLog

log = logging.getLogger("events")

async def email_handler(envelope):
    event = envelope["payload"].get("event")
    email = envelope["payload"].get("email", "unknown@example.com")
    
    log.info(f"[EMAIL] sending to {email} for {event}...")
    await asyncio.sleep(2)  # 👈 Simulate slow email API
    log.info(f"[EMAIL] ✅ sent to {email}")

async def analytics_handler(envelope):
    event = envelope["payload"].get("event")
    
    log.info(f"[ANALYTICS] tracking {event}...")
    await asyncio.sleep(1)  # 👈 Simulate API call
    log.info(f"[ANALYTICS] ✅ tracked {event}")

async def audit_handler(envelope):
    event_name = envelope["payload"].get("event")
    payload = envelope["payload"]
    
    log.info(f"[AUDIT] persisting {event_name}...")
    
    await sync_to_async(AuditLog.objects.create, thread_sensitive=False)(
        event_name=event_name,
        payload=payload
    )
    
    log.info(f"[AUDIT] ✅ persisted {event_name}")