from .models import Reminder
from django.utils import timezone

def reminder_count(request):
    if request.user.is_authenticated:
        count = Reminder.objects.filter(user=request.user, is_done=False, due_date__gte=timezone.now()).count()
        return {'pending_reminders_count': count}
    return {'pending_reminders_count': 0}
