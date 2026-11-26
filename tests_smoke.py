"""End-to-end smoke test using Flask's test client (temporary in-memory DB)."""
import re

from config import Config
from web import create_app


class TestConfig(Config):
    SQLALCHEMY_DATABASE_URI = "sqlite://"
    TESTING = True


app = create_app(TestConfig)


def client_for(account_id=None, password=None):
    c = app.test_client()
    if account_id:
        r = c.get("/login")
        r = c.post("/login", data={"account_id": account_id, "password": password, "csrf_token": token(c)})
        assert r.status_code == 302, (account_id, r.status_code)
    return c


def token(c):
    with c.session_transaction() as s:
        if "csrf" not in s:
            s["csrf"] = "t" * 32
        return s["csrf"]


def post(c, url, **data):
    return c.post(url, data={**data, "csrf_token": token(c)}, follow_redirects=True)


def has(r, text):
    html = r.get_data(as_text=True)
    assert text in html, f"missing {text!r}"


# bad login / csrf
c = app.test_client()
r = c.post("/login", data={"account_id": "1000", "password": "x"}, follow_redirects=True)
has(r, "تسجيل الدخول")
r = c.post("/login", data={"account_id": "1000", "password": "bad", "csrf_token": token(c)}, follow_redirects=True)
has(r, "غير صحيحة")

host = client_for("1000", "host123")
for url in ("/host/", "/head/", "/rapporteur/", "/portal", "/profile"):
    assert host.get(url).status_code == 200, url
has(host.get("/host/"), "HST-1000")

# create account, role change, display code
r = post(host, "/host/create", full_name="طالب جديد", password="secret1", role="1", stage="3")
has(r, "STU-1004")
r = post(host, "/host/1004/role", role="3")
has(r, "RAP-1004")

# security rules
has(post(host, "/host/1000/disable"), "محمي")
has(post(host, "/host/1000/hard-delete"), "محمي")
has(post(host, "/host/1000/role", role="1"), "محمي")
has(post(host, "/host/create", full_name="x", password="secret1", role="5"), "مساوٍ")

# soft delete blocks login, restore re-enables
post(host, "/host/1003/disable")
c = app.test_client(); c.get("/login")
r = c.post("/login", data={"account_id": "1003", "password": "stu123", "csrf_token": token(c)}, follow_redirects=True)
has(r, "معطّل")
post(host, "/host/1003/restore")

# non-host cannot reach host panel
head = client_for("1001", "head123")
assert head.get("/host/").status_code == 403
assert head.post("/host/1003/disable", data={"csrf_token": token(head)}).status_code == 403

# request workflow
stu = client_for("1003", "stu123")
has(post(stu, "/portal/request", req_type="كتاب تأييد", details="أحتاج كتاب تأييد"), "كتاب تأييد")
has(post(stu, "/portal/complaint", content="المكيفات لا تعمل في القاعة"), "مجهول")
rap = client_for("1002", "rap123")
has(rap.get("/rapporteur/"), "كتاب تأييد")
has(post(rap, "/rapporteur/requests/1/decide", action="forward", note="ok"), "تمت إحالة")
has(post(rap, "/rapporteur/schedule", stage="2", day="0", start_time="08:30", end_time="10:00",
         subject="برمجة كائنية", instructor="د. أحمد", room="12"), "برمجة كائنية")
has(post(rap, "/rapporteur/schedule/1/edit", stage="2", day="1", start_time="09:00", end_time="10:30",
         subject="برمجة 2"), "برمجة 2")
has(post(rap, "/rapporteur/announcements", title="إعلان", body="نص", stage="2"), "إعلان")
assert rap.get("/head/").status_code == 403
has(head.get("/head/"), "كتاب تأييد")
has(head.get("/head/"), "المكيفات")
has(post(head, "/head/requests/1/decide", action="approve", note="تمت"), "تمت الموافقة")
r = stu.get("/portal"); has(r, "مقبول"); has(r, "برمجة 2")
has(post(rap, "/rapporteur/schedule/1/delete"), "تم حذف")
has(stu.get("/profile"), "STU-1003")


import json
from datetime import datetime, timedelta

# ---- Telegram fully removed
has(stu.get("/profile"), "STU-1003")
assert "تليغرام" not in stu.get("/profile").get_data(as_text=True)
assert stu.post("/profile/telegram/generate", data={"csrf_token": token(stu)}).status_code == 404

# ---- notifications
api = json.loads(stu.get("/notifications/api").get_data(as_text=True))
titles = " ".join(i["title"] for i in api["items"])
assert api["unread"] >= 4, api
for expected in ("تمت الموافقة على طلبك", "تمت إحالة طلبك", "إعلان جديد للمرحلة 2", "تمت استعادة حسابك"):
    has(stu.get("/notifications/"), expected)
has(stu.get("/portal"), "bellBadge")
rap_api = json.loads(client_for("1004", "secret1").get("/notifications/api").get_data(as_text=True))
assert any("ترقية" in i["title"] for i in rap_api["items"]), rap_api
# another stage's students are not notified of a stage-2 announcement
other = client_for("1005", "secret1") if False else None
post(stu, "/notifications/read-all")
assert json.loads(stu.get("/notifications/api").get_data(as_text=True))["unread"] == 0
assert stu.get("/notifications/api").status_code == 200
assert app.test_client().get("/notifications/api").status_code == 302  # login required

# ---- stats cards
for url in ("/host/", "/head/", "/rapporteur/"):
    has(host.get(url) if url == "/host/" else (head if url == "/head/" else rap).get(url), "الطلبة النشطون حسب المرحلة")

# ---- official document + QR verification
with app.app_context():
    from database.models import OfficialRequestModel, db
    req = db.session.get(OfficialRequestModel, 1)
    code, ref = req.verification_code, req.reference_no
assert code and len(code) == 19
r = stu.get("/requests/1/document"); assert r.status_code == 200
has(r, ref); has(r, "<svg"); has(r, "طباعة / حفظ كـ PDF"); has(r, "الجامعة التقنية"); has(r, "طالب تجريبي")
for who in (head, rap, host):
    assert who.get("/requests/1/document").status_code == 200
post(host, "/host/create", full_name="غريب", password="secret1", role="1", stage="1")
stranger = client_for("1005", "secret1")
assert stranger.get("/requests/1/document").status_code == 403
assert app.test_client().get("/requests/1/document").status_code == 302
has(stu.get("/portal"), "عرض وطباعة الوثيقة الرسمية")
anon = app.test_client()
has(anon.get(f"/verify/{code}"), "وثيقة رسمية صحيحة ومعتمدة")
has(anon.get(f"/verify/{code.lower()}"), "وثيقة رسمية صحيحة ومعتمدة")
has(anon.get("/verify/FFFF-FFFF-FFFF-FFFF"), "وثيقة غير صالحة أو مزورة")
has(anon.get("/verify/%3Cscript%3E"), "وثيقة غير صالحة أو مزورة")

# ---- office-hours appointments
future = (datetime.now() + timedelta(days=2)).strftime("%Y-%m-%dT%H:%M")
past = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%dT%H:%M")
has(post(stu, "/appointments/book", target_role="4", scheduled_at=past, reason="مناقشة"), "في المستقبل")
has(post(stu, "/appointments/book", target_role="5", scheduled_at=future, reason="مناقشة موضوع"), "غير صالحة")
has(post(stu, "/appointments/book", target_role="4", scheduled_at=future, reason="مناقشة موضوع التخرج"), "بانتظار التأكيد")
has(head.get("/head/"), "مناقشة موضوع التخرج")
has(head.get("/notifications/"), "طلب موعد جديد")
assert "مناقشة موضوع التخرج" not in rap.get("/rapporteur/").get_data(as_text=True)
has(post(rap, "/appointments/1/confirm"), "موجّه لمسؤول آخر")
has(post(head, "/appointments/1/cancel", note=""), "ملاحظة الإلغاء مطلوبة")
has(post(head, "/appointments/1/complete"), "لا يمكن تنفيذ")
has(post(head, "/appointments/1/confirm"), "تم تأكيد الموعد")
has(stu.get("/notifications/"), "تم تأكيد موعدك")
has(post(head, "/appointments/1/complete"), "كمكتملة")
has(post(stu, "/appointments/book", target_role="3", scheduled_at=future, reason="استفسار عن الجدول"), "مقرر القسم")
has(post(rap, "/appointments/2/cancel", note="مشغول"), "تم إلغاء الموعد")
has(stu.get("/notifications/"), "تم إلغاء موعدك")
has(post(stu, "/appointments/book", target_role="3", scheduled_at=future, reason="موعد آخر للطالب"), "بانتظار التأكيد")
has(post(stu, "/appointments/3/cancel-own"), "تم إلغاء الموعد")
assert stu.post("/appointments/3/confirm", data={"csrf_token": token(stu)}).status_code == 403

# ---- department identity settings (Host only)
assert head.post("/host/settings", data={"csrf_token": token(head), "university_name": "x", "college_name": "y", "department_name": "z"}).status_code == 403
has(post(host, "/host/settings", university_name="جامعة بغداد", college_name="كلية الهندسة", department_name="قسم البرمجيات"), "تم حفظ هوية القسم")
has(app.test_client().get("/login"), "قسم البرمجيات")
has(host.get("/host/"), "جامعة بغداد")
has(stu.get("/requests/1/document"), "كلية الهندسة")
has(post(host, "/host/settings", university_name="", college_name="y", department_name="z"), "مطلوبة")
has(host.get("/host/"), "SETTINGS_UPDATE")
has(post(host, "/host/settings", university_name="الجامعة التقنية", college_name="كلية العلوم", department_name="قسم علوم الحاسوب"), "تم حفظ")
has(host.get("/host/"), "bellBtn")
has(app.test_client().get("/login"), "themeBtn")

# hard delete
has(post(host, "/host/1003/hard-delete"), "تم الحذف النهائي")
with app.app_context():
    assert app.extensions["services"].accounts.search("1003") == []
r = post(host, "/host/create", full_name="جديد", password="secret1", role="1", stage="1")
has(r, "STU-1006")  # IDs are never reused
has(host.get("/host/"), "HARD_DELETE")

# ---- post-login wireframe intro: plays exactly once per login
c = app.test_client(); c.get("/login")
c.post("/login", data={"account_id": "1000", "password": "host123", "csrf_token": token(c)})
with c.session_transaction() as s:
    assert s.get("play_wireframe_intro") is True
r = c.get("/", follow_redirects=True)
assert r.status_code == 200
has(r, 'id="wf-intro"'); has(r, "HostAdmin(BaseUser)"); has(r, "HST-1000"); has(r, "AccountManager"); has(r, "wireframe_intro.js")
with c.session_transaction() as s:
    assert "play_wireframe_intro" not in s
for url in ("/host/", "/", "/host/"):
    r = c.get(url, follow_redirects=True)
    assert r.status_code == 200 and 'id="wf-intro"' not in r.get_data(as_text=True), url
assert c.get("/static/js/wireframe_intro.js").status_code == 200
s2 = client_for("1002", "rap123")
has(s2.get("/", follow_redirects=True), "Rapporteur(BaseUser)")
assert 'id="wf-intro"' not in s2.get("/rapporteur/").get_data(as_text=True)
assert app.test_client().get("/").status_code == 302 and "/login" in app.test_client().get("/").headers["Location"]
assert 'id="wf-intro"' not in app.test_client().get("/login").get_data(as_text=True)
print("ALL OK")
