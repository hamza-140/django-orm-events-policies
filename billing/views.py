from decimal import Decimal

from django.http import JsonResponse
from django.contrib.auth import get_user_model
from django.views.decorators.csrf import csrf_exempt

from .models import Invoice
from .policy import can

User = get_user_model()


@csrf_exempt
def invoice_policy_check(request, invoice_id: int):
    """Sync view to avoid async ORM restrictions when evaluating policies."""
    if request.method != "GET":
        return JsonResponse({"detail": "Method not allowed"}, status=405)

    action = request.GET.get("action", "view_invoice")
    user_id = request.GET.get("user_id")
    if not user_id:
        return JsonResponse({"detail": "user_id is required"}, status=400)

    try:
        user = User.objects.get(id=user_id)
    except User.DoesNotExist:
        return JsonResponse({"detail": "User not found"}, status=404)

    try:
        invoice = Invoice.objects.get(id=invoice_id)
    except Invoice.DoesNotExist:
        return JsonResponse({"detail": "Invoice not found"}, status=404)

    result = can(action, user, invoice)

    data = {
        "action": action,
        "invoice_id": invoice.id,
        "user_id": user.id,
        "allowed": result.allowed,
        "reason": result.reason,
        "invoice": {
            "status": invoice.status,
            "amount": str(invoice.amount),
            "owner_id": invoice.owner_id,
        },
    }
    return JsonResponse(data)


@csrf_exempt
def invoice_update(request, invoice_id: int):
    """Demonstrate a real action guarded by the policy engine (edit_invoice)."""
    if request.method != "POST":
        return JsonResponse({"detail": "Method not allowed"}, status=405)

    user_id = request.GET.get("user_id")
    if not user_id:
        return JsonResponse({"detail": "user_id is required"}, status=400)

    try:
        user = User.objects.get(id=user_id)
    except User.DoesNotExist:
        return JsonResponse({"detail": "User not found"}, status=404)

    try:
        invoice = Invoice.objects.get(id=invoice_id)
    except Invoice.DoesNotExist:
        return JsonResponse({"detail": "Invoice not found"}, status=404)

    decision = can("edit_invoice", user, invoice)
    if not decision.allowed:
        return JsonResponse({
            "allowed": False,
            "reason": decision.reason,
            "invoice_id": invoice.id,
        }, status=403)

    # Apply updates (amount, status, title) if provided
    data = request.POST.dict() if request.content_type == "application/x-www-form-urlencoded" else {}
    if request.body and not data:
        # try JSON
        import json
        try:
            data = json.loads(request.body)
        except json.JSONDecodeError:
            return JsonResponse({"detail": "Invalid JSON"}, status=400)

    if "amount" in data:
        try:
            invoice.amount = Decimal(str(data["amount"]))
        except Exception:
            return JsonResponse({"detail": "Invalid amount"}, status=400)

    if "status" in data:
        if data["status"] not in dict(Invoice.STATUS_CHOICES):
            return JsonResponse({"detail": "Invalid status"}, status=400)
        invoice.status = data["status"]

    if "title" in data:
        invoice.title = str(data["title"])

    invoice.save()

    return JsonResponse({
        "allowed": True,
        "reason": decision.reason,
        "invoice": {
            "id": invoice.id,
            "title": invoice.title,
            "amount": str(invoice.amount),
            "status": invoice.status,
            "owner_id": invoice.owner_id,
        },
    })
