from dataclasses import dataclass
from decimal import Decimal
from typing import Callable, Dict, List, Optional

from django.contrib.auth.models import AbstractUser

from .models import Invoice


@dataclass
class PolicyResult:
    allowed: bool
    reason: str


class PolicyRegistry:
    def __init__(self):
        self._rules: Dict[str, List[Callable]] = {}

    def register(self, action: str, rule: Callable):
        self._rules.setdefault(action, []).append(rule)

    def rules(self, action: str) -> List[Callable]:
        return self._rules.get(action, [])


registry = PolicyRegistry()


def can(action: str, user: AbstractUser, obj, context: Optional[dict] = None) -> PolicyResult:
    ctx = context or {}
    for rule in registry.rules(action):
        result = rule(user, obj, ctx)
        if result is None:
            continue
        if result.allowed:
            return result
    return PolicyResult(False, "Denied by default policy")


# Utility checks

def _is_group(user: AbstractUser, name: str) -> bool:
    return user and user.groups.filter(name__iexact=name).exists()


def _is_supervisor(user: AbstractUser) -> bool:
    return bool(user and (user.is_staff or user.is_superuser))


# Invoice policies

def invoice_owner_can_edit_before_approval(user, invoice: Invoice, ctx) -> Optional[PolicyResult]:
    if invoice.owner_id == user.id and invoice.status != Invoice.STATUS_APPROVED:
        return PolicyResult(True, "Owner can edit before approval")
    return None


def manager_can_edit_under_5k(user, invoice: Invoice, ctx) -> Optional[PolicyResult]:
    if _is_group(user, "manager") and invoice.amount <= Decimal("5000") and invoice.status != Invoice.STATUS_APPROVED:
        return PolicyResult(True, "Manager can edit invoices under 5k before approval")
    return None


def finance_can_view(user, invoice: Invoice, ctx) -> Optional[PolicyResult]:
    if _is_group(user, "finance"):
        return PolicyResult(True, "Finance can view any invoice")
    return None


def supervisor_can_view(user, invoice: Invoice, ctx) -> Optional[PolicyResult]:
    if _is_supervisor(user):
        return PolicyResult(True, "Staff/superuser can view")
    return None


# Register rules
registry.register("edit_invoice", invoice_owner_can_edit_before_approval)
registry.register("edit_invoice", manager_can_edit_under_5k)

registry.register("view_invoice", finance_can_view)
registry.register("view_invoice", supervisor_can_view)
registry.register("view_invoice", invoice_owner_can_edit_before_approval)
