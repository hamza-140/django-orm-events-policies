from .bus import bus
from .handlers import email_handler, analytics_handler, audit_handler

# Event names
USER_REGISTERED = "USER_REGISTERED"
ORDER_PLACED = "ORDER_PLACED"
USER_DELETED = "USER_DELETED"
USER_GROUPS_CHANGED = "USER_GROUPS_CHANGED"

# Register handlers
bus.on(USER_REGISTERED, email_handler)
bus.on(USER_REGISTERED, analytics_handler)
bus.on(USER_REGISTERED, audit_handler)

bus.on(ORDER_PLACED, email_handler)
bus.on(ORDER_PLACED, analytics_handler)
bus.on(ORDER_PLACED, audit_handler)

# New ones
bus.on(USER_DELETED, audit_handler)
bus.on(USER_GROUPS_CHANGED, audit_handler)
