"""Official request lifecycle:
pending_rapporteur -> pending_head -> approved | rejected
"""
from datetime import datetime

from sqlalchemy import select

from core.exceptions import PermissionDenied, ValidationError, WorkflowError
from core.managers import AuditLogger
from core.users import BaseUser
from database.models import OfficialRequestModel, RequestStatus


class RequestWorkflow:
    REQUEST_TYPES = ("تأجيل امتحان", "إجازة", "كتاب تأييد", "اعتراض درجة")

    def __init__(self, session, audit: AuditLogger, notifier, documents):
        self._s = session
        self._audit = audit
        self._notifier = notifier
        self._documents = documents

    def _notify(self, req, title, message, link="/portal#requests"):
        self._notifier.push(req.student_id, title, message, "request", link)

    def _get(self, request_id: int) -> OfficialRequestModel:
        req = self._s.get(OfficialRequestModel, int(request_id))
        if req is None:
            raise WorkflowError("الطلب غير موجود")
        return req

    # -------------------------------------------------------------- student
    def submit(self, actor: BaseUser, req_type: str, details: str) -> OfficialRequestModel:
        if not actor.has_permission("submit_request"):
            raise PermissionDenied("ليست لديك صلاحية تقديم الطلبات")
        if req_type not in self.REQUEST_TYPES:
            raise ValidationError("نوع الطلب غير صالح")
        details = (details or "").strip()
        if len(details) < 5:
            raise ValidationError("يرجى كتابة تفاصيل الطلب")
        req = OfficialRequestModel(student_id=actor.account_id, req_type=req_type, details=details)
        self._s.add(req)
        self._s.commit()
        return req

    # ------------------------------------------------------------ rapporteur
    def rapporteur_forward(self, actor: BaseUser, request_id: int, note: str = "") -> OfficialRequestModel:
        req = self._review_guard(actor, request_id)
        req.status = RequestStatus.PENDING_HEAD
        req.rapporteur_note = (note or "").strip() or None
        self._audit.log(AuditLogger.REQUEST_REVIEW, actor.account_id, req.student_id,
                        f"إحالة الطلب #{req.id} ({req.req_type}) إلى رئيس القسم")
        self._notify(req, "تمت إحالة طلبك", f"أحالَ مقرر القسم طلبك ({req.req_type}) إلى رئيس القسم")
        self._s.commit()
        return req

    def rapporteur_reject(self, actor: BaseUser, request_id: int, reason: str) -> OfficialRequestModel:
        req = self._review_guard(actor, request_id)
        reason = (reason or "").strip()
        if not reason:
            raise ValidationError("سبب الرفض مطلوب")
        req.status = RequestStatus.REJECTED
        req.rejected_by = "rapporteur"
        req.rapporteur_note = reason
        self._audit.log(AuditLogger.REQUEST_REVIEW, actor.account_id, req.student_id,
                        f"رفض الطلب #{req.id} ({req.req_type}): {reason}")
        self._notify(req, "تم رفض طلبك", f"رفض المقرر طلبك ({req.req_type}). السبب: {reason}")
        self._s.commit()
        return req

    def _review_guard(self, actor: BaseUser, request_id: int) -> OfficialRequestModel:
        if not actor.has_permission("review_requests"):
            raise PermissionDenied("ليست لديك صلاحية مراجعة الطلبات")
        req = self._get(request_id)
        if req.status != RequestStatus.PENDING_RAPPORTEUR:
            raise WorkflowError("الطلب ليس في مرحلة مراجعة المقرر")
        return req

    # ------------------------------------------------------------------ head
    def head_approve(self, actor: BaseUser, request_id: int, note: str = "") -> OfficialRequestModel:
        req = self._head_guard(actor, request_id)
        req.status = RequestStatus.APPROVED
        req.head_note = (note or "").strip() or None
        req.approved_at = datetime.now()
        req.approved_by_name = actor.full_name
        self._documents.issue_code(req)
        self._audit.log(AuditLogger.REQUEST_APPROVAL, actor.account_id, req.student_id,
                        f"الموافقة على الطلب #{req.id} ({req.req_type})")
        self._s.flush()
        self._notify(req, "تمت الموافقة على طلبك", f"وافق رئيس القسم على طلبك ({req.req_type}). يمكنك الآن طباعة الوثيقة الرسمية.",
                     f"/requests/{req.id}/document")
        self._s.commit()
        return req

    def head_reject(self, actor: BaseUser, request_id: int, note: str = "") -> OfficialRequestModel:
        req = self._head_guard(actor, request_id)
        req.status = RequestStatus.REJECTED
        req.rejected_by = "head"
        req.head_note = (note or "").strip() or None
        self._audit.log(AuditLogger.REQUEST_APPROVAL, actor.account_id, req.student_id,
                        f"رفض الطلب #{req.id} ({req.req_type})")
        self._notify(req, "تم رفض طلبك", f"رفض رئيس القسم طلبك ({req.req_type})" + (f". ملاحظة: {req.head_note}" if req.head_note else ""))
        self._s.commit()
        return req

    def _head_guard(self, actor: BaseUser, request_id: int) -> OfficialRequestModel:
        if not actor.has_permission("approve_requests"):
            raise PermissionDenied("ليست لديك صلاحية اعتماد الطلبات")
        req = self._get(request_id)
        if req.status != RequestStatus.PENDING_HEAD:
            raise WorkflowError("الطلب ليس بانتظار رئيس القسم")
        return req

    # --------------------------------------------------------------- queries
    def by_status(self, status: str, limit: int | None = None) -> list[OfficialRequestModel]:
        stmt = (select(OfficialRequestModel).where(OfficialRequestModel.status == status)
                .order_by(OfficialRequestModel.created_at))
        if limit:
            stmt = stmt.limit(limit)
        return list(self._s.scalars(stmt))

    def for_student(self, student_id: int) -> list[OfficialRequestModel]:
        stmt = (select(OfficialRequestModel).where(OfficialRequestModel.student_id == student_id)
                .order_by(OfficialRequestModel.created_at.desc()))
        return list(self._s.scalars(stmt))

    def recently_approved(self, limit: int = 10) -> list[OfficialRequestModel]:
        stmt = (select(OfficialRequestModel).where(OfficialRequestModel.status == RequestStatus.APPROVED)
                .order_by(OfficialRequestModel.approved_at.desc()).limit(limit))
        return list(self._s.scalars(stmt))

    def recently_decided(self, limit: int = 15) -> list[OfficialRequestModel]:
        stmt = (select(OfficialRequestModel)
                .where(OfficialRequestModel.status.in_([RequestStatus.APPROVED, RequestStatus.REJECTED]))
                .order_by(OfficialRequestModel.updated_at.desc()).limit(limit))
        return list(self._s.scalars(stmt))
