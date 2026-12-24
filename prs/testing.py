"""Shared helpers for creating model instances in tests with model-bakery."""

import random

from django.contrib.auth import get_user_model
from model_bakery import baker


def pick(model, queryset=None):
    """Return a random existing instance of ``model``."""
    qs = model._default_manager.all() if queryset is None else queryset
    return random.choice(list(qs))


def make(model, _quantity=None, **attrs):
    """Create model instances with model-bakery, avoiding throwaway audit users.

    ``AuditMixin.save()`` overwrites the required ``creator``/``modifier`` FKs with
    the current user (or user id 1), but model-bakery would otherwise create an
    extra user for each one before saving. Default those FKs to an existing user.
    """
    field_names = {field.name for field in model._meta.get_fields()}
    audit_fields = {"creator", "modifier"} & field_names
    if audit_fields:
        user = get_user_model().objects.order_by("pk").first()
        if user is not None:
            for field in audit_fields:
                attrs.setdefault(field, user)

    if _quantity is not None:
        return baker.make(model, _quantity=_quantity, **attrs)
    return baker.make(model, **attrs)
