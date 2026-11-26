"""Shared view helpers."""
from functools import wraps

from flask import abort, current_app, g, redirect, request, url_for


def services():
    return current_app.extensions["services"]


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if g.actor is None:
            return redirect(url_for("auth.login"))
        return view(*args, **kwargs)
    return wrapped


def permission_required(permission: str):
    def decorator(view):
        @wraps(view)
        @login_required
        def wrapped(*args, **kwargs):
            if not g.actor.has_permission(permission):
                abort(403)
            return view(*args, **kwargs)
        return wrapped
    return decorator
