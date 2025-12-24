from django.http import JsonResponse
from .models import AuditLog


def audit_logs(request):
    """List recent audit log entries for verification."""
    limit = int(request.GET.get('limit', 50))
    event_filter = request.GET.get('event')
    
    qs = AuditLog.objects.all()
    
    if event_filter:
        qs = qs.filter(event_name=event_filter)
    
    logs = qs.order_by('-created_at')[:limit]
    
    data = {
        'count': qs.count(),
        'logs': [
            {
                'id': log.id,
                'event_name': log.event_name,
                'payload': log.payload,
                'created_at': log.created_at.isoformat(),
            }
            for log in logs
        ]
    }
    
    return JsonResponse(data, safe=False)
