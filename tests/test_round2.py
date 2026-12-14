from io import BytesIO
from zipfile import ZIP_DEFLATED, ZipFile

import pytest
from reportlab.pdfgen.canvas import Canvas

from briefready import create_app
from briefready.imports import LIMIT, pdf_text


def test_public_demo_stays_local():
    demo = create_app({"TESTING": True, "PUBLIC_DEMO": True, "GEMINI_API_KEY": "unused"})
    client = demo.test_client()
    assert b"Use fictional data only" in client.get("/").data
    response = client.post("/api/analyze", json={"mode":"gemini","request":"Build a site."})
    assert response.status_code == 503
    assert analysis(client)["mode"] == "local"

REQUEST = "Build a website for students. Include search. Launch soon."


@pytest.fixture
def app(tmp_path):
    return create_app({"TESTING": True, "HISTORY_PATH": str(tmp_path / "history.sqlite3"),
                       "GEMINI_API_KEY": ""})


@pytest.fixture
def client(app):
    return app.test_client()


def analysis(client, text=REQUEST, **kwargs):
    response = client.post("/api/analyze", json={"request": text, **kwargs})
    assert response.status_code == 200, response.json
    return response.json


def docx(text, *, extra=None, dtd=""):
    out = BytesIO()
    with ZipFile(out, "w", compression=ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", """<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
            <Override PartName="/word/document.xml"
            ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/></Types>""")
        z.writestr("word/document.xml", f"""{dtd}<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
          <w:body><w:p><w:r><w:t>{text}</w:t></w:r></w:p></w:body></w:document>""")
        if extra:
            z.writestr(*extra)
    return out.getvalue()


def source_pdf(pages=1, text=REQUEST):
    out = BytesIO()
    c = Canvas(out)
    for _ in range(pages):
        if text:
            c.drawString(20, 775, text)
        c.showPage()
    c.save()
    return out.getvalue()


def upload(client, raw, name, mime=None):
    parts = (BytesIO(raw), name)
    return client.post("/api/upload", data={"file": parts + (mime,) if mime else parts})


@pytest.mark.parametrize("name,raw", [
    ("source.txt",REQUEST.encode("utf-8-sig")), ("source.docx",docx(REQUEST)),
    ("source.pdf",source_pdf())
])
def test_upload_to_refinement_and_export(client, name, raw, tmp_path):
    response = upload(client, raw, name)
    assert response.status_code == 200, response.json
    assert response.json["text"] == REQUEST
    first = analysis(client, response.json["text"])
    after = analysis(client, answers={"budget":"USD 10000","timeline":"In 4 weeks"})
    assert after["score"] == first["score"] + 20
    edited = after["brief"] + "\nEdited for client review\nAPPROVED PRIORITIES\n- [High] Include search."
    pdf = client.post("/api/pdf",json={"text":edited,"mode":"local","edited":True})
    assert pdf.mimetype == "application/pdf" and pdf.data.startswith(b"%PDF-")
    assert "attachment" in pdf.headers["Content-Disposition"]
    output = pdf_text(pdf.data)
    for phrase in ["In 4 weeks","USD 10000","Edited for client review","Approved priorities","[High] Include search."]:
        assert phrase in output
    assert not (tmp_path / "history.sqlite3").exists()


@pytest.mark.parametrize("name,data", [
    ("a.exe",b"test"), ("file.pdf",b"not pdf"), ("file.pdf",b"%PDF-1\nbroken %%EOF"),
    ("empty.pdf",source_pdf(text="")), ("long.pdf",source_pdf(21)),
    ("a.txt",b"not\x00plain"), ("a.txt",b"\xff\xfe"), ("a.txt",b""),
    ("a.txt",b"x"*8001), ("a.txt",b"a"*(LIMIT+1)),
    ("a.docx",b"PK\x03\x04zzz"), ("a.docx",docx("studio",extra=("word/vbaProject.bin","bad"))),
    ("a.docx",docx("hello",extra=("../test.txt","bad"))),
    ("a.docx",docx("hello",extra=("stuff","a"*2**20))),
    ("a.docx",docx("hello",dtd="<!DOCTYPE document>")),
])
def test_reject_files(client, name, data):
    response = upload(client,data,name)
    assert response.status_code in (400,413) and response.json["error"]


def test_type_and_size(client):
    assert upload(client,b"hello","hello.txt","application/pdf").status_code == 400
    assert upload(client,b"x"*(LIMIT + 2**16),"file.txt").status_code == 413
    assert client.post("/api/upload").status_code == 400
    assert client.post("/api/pdf",json={"text":"  ","mode":"local","edited":True}).status_code == 400


def test_long_pdf_wraps(client):
    response = client.post("/api/pdf",json={"text":"<b>literal</b>\n" + ("longtoken" * 1000) + "\nEND",
                                            "mode":"local","edited":True})
    text = pdf_text(response.data)
    assert "Page 2" in text and "END" in text and "<b>literal</b>" in text


@pytest.mark.parametrize("key,request_text,answer", [
    ("timeline","Launch by March 10. Launch by April 15.","Launch by March 10."),
    ("budget","The budget is $6,000. The budget is $9,000.","USD 9000"),
    ("scope","Include online payments. Do not include online payments.","Include online payments."),
])
def test_conflicts_are_unclear_until_answered(client,key,request_text,answer):
    before = analysis(client,request_text)
    row = next(row for row in before["rows"] if row["key"] == key)
    assert row["status"] == "Unclear" and row["conflict"]
    assert row["points"] * 2 == row["weight"]
    assert all(item["quote"] in request_text for item in row["evidence"])
    assert before["questions"][0]["priority"] == "High"
    assert before["questions"][0]["question"] == row["conflict"]
    after = analysis(client,request_text,answers={key:answer})
    resolved = next(row for row in after["rows"] if row["key"] == key)
    assert resolved["status"] == "Confirmed" and not resolved["conflict"]
    assert resolved["evidence"][0]["id"] != row["evidence"][0]["id"]


def test_single_budget_range(client):
    row = next(row for row in analysis(client,"Budget between $1000 and $2000.")["rows"] if row["key"]=="budget")
    assert row["conflict"] is None


def test_unassigned_vague_text_is_visible_without_creating_new_requirements(client):
    result = analysis(client,"Build a portal. Make it modern and fast.")
    assert any("modern" in warning and "fast" in warning for warning in result["warnings"])
    assert "modern" not in result["brief"]


def test_a_complete_demo_is_reproducible(client):
    source = ("Build an inventory dashboard. The target audience is warehouse managers. "
              "Users must be able to search products by SKU. Include CSV export. Delivery is due in 6 weeks. "
              "The budget is USD 12,000. Acceptance requires all 20 stock reconciliation tests to pass.")
    result = analysis(client, source)
    assert result["score"] == 100 and not result["questions"]
    assert result["rows"][1]["evidence"][0]["suggested"] == "High"
    assert "APPROVED PRIORITIES" not in result["brief"]


def test_no_storage_with_malformed_input(client):
    assert client.post("/api/analyze",json={"request":"text"+chr(55296)}).status_code == 400
    assert client.post("/api/history",json={"consent":True}).status_code == 400


def test_file_parser_timeout(client,monkeypatch):
    import subprocess
    def timeout(*args,**kwargs):
        raise subprocess.TimeoutExpired("worker", 12)
    monkeypatch.setattr(subprocess,"run",timeout)
    response = upload(client, source_pdf(),"timeout.pdf")
    assert response.status_code == 400 and "timed out" in response.json["error"]


def test_failed_storage_stays_recoverable(client,app,tmp_path):
    blocker = tmp_path / "file"
    blocker.write_text("test")
    app.config["HISTORY_PATH"] = str(blocker / "database")
    response = client.post("/api/history",json=snapshot(client))
    assert response.status_code == 503 and "Download" in response.json["error"]


def snapshot(client):
    result = analysis(client)
    priority_id = result["rows"][1]["evidence"][0]["id"]
    return {"title":"Sample", "consent":True, "input":{"request":REQUEST},
            "draft":result["brief"] + " manual change", "approved":{priority_id:"High"},
            "completed":["Include search."]}


def test_consent_and_isolation(client,app,tmp_path):
    data = snapshot(client)
    for consent in [False, None, 1]:
        assert client.post("/api/history",json={**data,"consent":consent}).status_code == 400
    assert client.get("/api/history").json == {"projects":[]}
    assert not (tmp_path / "history.sqlite3").exists()
    saved = client.post("/api/history",json=data)
    assert saved.status_code == 201
    assert "HttpOnly" in saved.headers["Set-Cookie"] and "SameSite=Strict" in saved.headers["Set-Cookie"]
    path = "/api/history/" + saved.json["id"]
    assert len(client.get("/api/history").json["projects"]) == 1
    other = app.test_client()
    other.post("/api/history",json=snapshot(other))
    assert other.get(path).status_code == other.delete(path).status_code == 404
    item = client.get(path).json
    assert item["approved"] == data["approved"] and item["completed"] == data["completed"]
    assert item["draft"] == data["draft"] and "manual change" not in item["analysis"]["brief"]
    assert client.delete(path,headers={"Sec-Fetch-Site":"cross-site"}).status_code == 403
    assert client.delete(path).status_code == 204
    assert client.get(path).status_code == 404
    assert client.get("/api/history").json["projects"] == []


def test_reject_stale_approvals_and_forged_evidence(client):
    data = snapshot(client)
    for patch in [{"approved":{"1234567890abcdef":"High"}},{"completed":["Invent checkout"]},
                  {"input":{"mode":"gemini","request":REQUEST}},{"analysis":{"score":100}}]:
        assert client.post("/api/history",json={**data,**patch}).status_code == 400


@pytest.mark.parametrize("exc,expected", [(TimeoutError("secret"),504),
    (type("Quota",(Exception,),{"code":429})("secret"),429)])
def test_provider_failure_local_is_explicit(client,monkeypatch,exc,expected):
    from google.genai import models
    client.application.config["GEMINI_API_KEY"] = "test-only"
    def fail(*args,**kwargs):
        raise exc
    monkeypatch.setattr(models.Models,"generate_content",fail)
    response = client.post("/api/analyze",json={"request":REQUEST,"mode":"gemini"})
    assert response.status_code == expected
    assert "secret" not in response.text and "Local rules" in response.text
    assert analysis(client)["mode"] == "local"


@pytest.mark.parametrize("code,message,expected", [
    (400, "API_KEY_INVALID", "rejected the Gemini key"),
    (403, "reported as leaked", "blocked"),
    (403, "forbidden", "permissions"),
    (404, "missing", "model is unavailable"),
])
def test_safe_provider_diagnostics(client,monkeypatch,code,message,expected):
    from google.genai import models
    client.application.config["GEMINI_API_KEY"] = "test-only"
    def fail(*args,**kwargs):
        raise type("Error",(Exception,),{"code":code})(message + " private-example")
    monkeypatch.setattr(models.Models,"generate_content",fail)
    response = client.post("/api/analyze",json={"request":REQUEST,"mode":"gemini"})
    assert response.status_code == 502 and expected in response.json["error"]
    assert "private-example" not in response.text


def test_gemini_misclassification_requires_review(client,monkeypatch):
    from briefready import gemini
    from briefready.schema import Extraction
    client.application.config["GEMINI_API_KEY"] = "test-only"
    def extract(*args):
        return Extraction(findings=[dict(category="audience",quote="Build an app.",unclear=False)])
    monkeypatch.setattr(gemini,"extract",extract)
    result = analysis(client,"Build an app.",mode="gemini")
    assert next(row for row in result["rows"] if row["key"] == "audience")["status"] == "Unclear"
