from flask import Blueprint, abort, current_app, g, render_template, request

from database.models import OfficialRequestModel, RequestStatus, db

from ..helpers import login_required, services

bp = Blueprint("documents", __name__)

STAFF_PERMS = ("review_requests", "approve_requests", "manage_accounts")


@bp.get("/requests/<int:request_id>/document")
@login_required
def document(request_id):
    req = db.session.get(OfficialRequestModel, request_id)
    if req is None or req.status != RequestStatus.APPROVED or not req.verification_code:
        abort(404)
    is_owner = req.student_id == g.user.account_id
    if not is_owner and not any(g.actor.has_permission(p) for p in STAFF_PERMS):
        abort(403)
    svc = services()
    base = current_app.config.get("PUBLIC_BASE_URL") or request.url_root
    url = svc.documents.verification_url(base, req.verification_code)
    return render_template("document.html", req=req, qr_svg=svc.documents.qr_svg(url), verify_url=url)


@bp.get("/verify/<code>")
def verify(code):
    """Public route: no login required."""
    result = services().documents.verify(code)
    return render_template("verify.html", result=result, code=code[:32])
