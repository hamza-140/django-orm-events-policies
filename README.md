# Django Performance + Events + Policy Lab

A single Django project demonstrating three senior-level concepts:

1. **Query Performance Lab** — one endpoint, three ORM strategies.
2. **Event-Driven Django (no Celery)** — async/event bus + signals + background tasks.
3. **Policy-Based Access Control (not RBAC)** — explicit rules and reasons.

---
## 1) Query Performance Lab
- **Endpoint:** `/compare/users/<id>?mode=naive|optimized|advanced`
- **Modes:**
  - `naive`: fetch user → posts → per-post comment count (intentional N+1).
  - `optimized`: `select_related/prefetch_related` to fetch posts+comments in 3 queries.
  - `advanced`: `annotate(Count("comments"))` so DB computes counts.
- **Middleware:** `Lab.middleware.QueryLoggingMiddleware` logs per-request query count, total SQL time, and repeated SQL (N+1 warning).
- **Debugging:** django-debug-toolbar included.

## 2) Event-Driven Django (No Celery)
- **Events:** `USER_REGISTERED`, `ORDER_PLACED`, `USER_DELETED`, `USER_GROUPS_CHANGED`.
- **Dispatch:** `eventing.bus.bus.dispatch(event, payload)` wraps payload with id/timestamp and schedules handlers on a dedicated background asyncio loop (async) or thread pool (sync).
- **Handlers:** `email_handler`, `analytics_handler` (async), `audit_handler` (persists to `AuditLog`).
- **Publishers:**
  - `/orders/place` (async view) emits `ORDER_PLACED`.
  - User `post_save` signal emits `USER_REGISTERED` on creation; `post_delete` emits `USER_DELETED`; `m2m_changed` on groups emits `USER_GROUPS_CHANGED`.
- **Observability:** `GET /audit-logs` shows persisted events; console logs show dispatch + handler progress.
- **Why signals alone aren’t enough:** signals are in-process/sync, can block requests, lack retry/backpressure, and create hidden coupling—bus centralizes registration and runs work off-thread/loop.

## 3) Policy-Based Access Control (PBAC)
- **Model:** `billing.Invoice(owner, amount, status draft/submitted/approved, title)`.
- **Engine:** `billing.policy.can(action, user, obj)` iterates registered rules and returns first allow; otherwise deny with reason.
- **Rules:**
  - `edit_invoice`: owner can edit before approval; managers (group "manager") can edit under 5k before approval.
  - `view_invoice`: finance group can view; staff/superuser can view; owner can view.
- **Endpoints:**
  - `GET /policies/invoices/<id>/can?action=edit_invoice|view_invoice&user_id=<uid>` — dry-run decision with reason.
  - `POST /invoices/<id>/update?user_id=<uid>` — real action; applies changes if `can("edit_invoice", ...)` allows.

---
## Quickstart
```bash
# Install deps (already using venv per context)
pip install -r requirements.txt  # or ensure django, djangorestframework, uvicorn, debug-toolbar, whitenoise

# Migrate
python manage.py migrate

# Run ASGI server (needed for async bus)
uvicorn Lab.asgi:application --reload
```

### Seed sample data (optional)
```python
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from billing.models import Invoice
User = get_user_model()
manager, _ = Group.objects.get_or_create(name="manager")
finance, _ = Group.objects.get_or_create(name="finance")
owner = User.objects.create_user(username="owner", password="pass")
mgr = User.objects.create_user(username="mgr", password="pass")
fin = User.objects.create_user(username="fin", password="pass")
mgr.groups.add(manager)
fin.groups.add(finance)
inv1 = Invoice.objects.create(owner=owner, amount=4500, title="Laptop", status=Invoice.STATUS_SUBMITTED)
inv2 = Invoice.objects.create(owner=owner, amount=6000, title="Server", status=Invoice.STATUS_SUBMITTED)
inv3 = Invoice.objects.create(owner=owner, amount=4500, title="Approved", status=Invoice.STATUS_APPROVED)
```

### Try the endpoints
- Compare ORM strategies: `GET /compare/users/1?mode=naive|optimized|advanced`
- Place order (fires events):
```bash
curl -X POST http://127.0.0.1:8000/orders/place \
  -H "Content-Type: application/json" \
  -d '{"user_id":1,"items":[{"sku":"A1","qty":2}],"total":99.99,"email":"test@example.com"}'
```
- View audit logs: `GET /audit-logs`
- Check policy decision:
```bash
curl "http://127.0.0.1:8000/policies/invoices/INV_ID/can?action=edit_invoice&user_id=USER_ID"
```
- Perform guarded update:
```bash
curl -X POST "http://127.0.0.1:8000/invoices/INV_ID/update?user_id=USER_ID" \
  -H "Content-Type: application/json" \
  -d '{"amount": 4999.99, "status": "submitted", "title": "Laptop PO"}'
```

---
## Talking points (for interviews)
- **ORM:** show N+1 in naive mode, then eliminate with prefetch/select_related, then push aggregation to DB with annotate/raw SQL.
- **Events:** decouple publishers/handlers, run async without Celery, and persist audits; explain why signals alone block and hide coupling.
- **PBAC:** explicit per-action rules with reasons; testable and composable; better than role-only checks.
