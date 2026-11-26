"""Official document verification (offline QR codes)."""
import secrets
from dataclasses import dataclass
from datetime import datetime

import segno
from sqlalchemy import select

from database.models import OfficialRequestModel, RequestStatus


@dataclass(frozen=True)
class VerificationResult:
    valid: bool
    request: OfficialRequestModel | None = None


class DocumentVerificationService:
    """Issues unique verification codes and validates them without any network call."""

    def __init__(self, session):
        self._s = session

    # ----------------------------------------------------------------- codes
    def issue_code(self, req: OfficialRequestModel) -> str:
        """Generates a cryptographically random, unique code (e.g. 3F9A-C21B-77D0-5E4A)."""
        while True:
            raw = secrets.token_hex(8).upper()
            code = "-".join(raw[i:i + 4] for i in range(0, 16, 4))
            if not self._s.scalar(select(OfficialRequestModel.id)
                                  .where(OfficialRequestModel.verification_code == code)):
                req.verification_code = code
                return code

    @staticmethod
    def _normalize(code: str | None) -> str:
        return (code or "").strip().upper()[:32]

    def verify(self, code: str | None) -> VerificationResult:
        code = self._normalize(code)
        if not code:
            return VerificationResult(False)
        req = self._s.scalar(select(OfficialRequestModel).where(
            OfficialRequestModel.verification_code == code,
            OfficialRequestModel.status == RequestStatus.APPROVED))
        return VerificationResult(req is not None, req)

    # ------------------------------------------------------------------- QR
    @staticmethod
    def qr_svg(url: str) -> str:
        """Inline SVG QR code, generated fully offline."""
        return segno.make(url, error="m").svg_inline(scale=4, border=1, dark="#000000", light="#ffffff")

    @staticmethod
    def verification_url(base_url: str, code: str) -> str:
        return f"{base_url.rstrip('/')}/verify/{code}"
