from django.db.models.signals import post_save, post_delete, m2m_changed, pre_save
from django.core.exceptions import ValidationError
from django.dispatch import receiver

from users.models import User
from .bus import bus
from .registry import USER_REGISTERED, USER_DELETED, USER_GROUPS_CHANGED

@receiver(post_save, sender=User)
def _user_registered(sender, instance: User, created: bool, **kwargs):
    if not created:
        return
    payload = {
        "event": USER_REGISTERED,
        "user_id": instance.id,
        "username": instance.username,
        "email": instance.email,
        "subject": "Welcome to the platform!",
    }
    bus.dispatch(USER_REGISTERED, payload)

@receiver(post_delete, sender=User)
def _user_deleted(sender, instance: User, **kwargs):
    payload = {
        "event": USER_DELETED,
        "user_id": instance.id,
        "username": instance.username,
        "email": instance.email,
    }
    bus.dispatch(USER_DELETED, payload)

@receiver(m2m_changed, sender=User.groups.through)
def _user_groups_changed(sender, instance: User, action, pk_set, **kwargs):
    if action not in {"post_add", "post_remove", "post_clear"}:
        return
    payload = {
        "event": USER_GROUPS_CHANGED,
        "user_id": instance.id,
        "username": instance.username,
        "action": action,
        "group_ids": list(pk_set) if pk_set else [],
    }
    bus.dispatch(USER_GROUPS_CHANGED, payload)



@receiver(pre_save, sender=User)
def _user_pre_save(sender, instance: User, **kwargs):
    if instance.email:
        instance.email = instance.email.lower().strip()
    if not instance.username:
        raise ValidationError("Username is required")