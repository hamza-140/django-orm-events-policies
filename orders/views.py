import json
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt

from eventing.bus import bus
from eventing.registry import ORDER_PLACED


@csrf_exempt
async def place_order(request):
    if request.method != "POST":
        return JsonResponse({"detail": "Method not allowed"}, status=405)

    try:
        data = json.loads(request.body or b"{}")
    except json.JSONDecodeError:
        return JsonResponse({"detail": "Invalid JSON"}, status=400)

    user_id = data.get("user_id")
    items = data.get("items", [])
    total = data.get("total", 0)

    payload = {
        "event": ORDER_PLACED,
        "user_id": user_id,
        "items": items,
        "total": total,
        "email": data.get("email"),
        "subject": "Your order confirmation",
    }

    # Fire-and-forget dispatch; handlers run in background
    bus.dispatch(ORDER_PLACED, payload)

    return JsonResponse({"status": "queued", "event": ORDER_PLACED})
