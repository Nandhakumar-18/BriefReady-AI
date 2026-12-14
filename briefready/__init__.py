import os
from collections import deque
from io import BytesIO
from threading import Lock
from time import monotonic

from flask import Flask, Request, jsonify, render_template, request, send_file
from pydantic import ValidationError

from .engine import TOPICS, analyze
from .gemini import AnalysisError
from .schema import AnalysisRequest, Export
from .export import render_pdf
from .history import history
from .imports import LIMIT, InvalidDocument, read_upload


class MemoryRequest(Request):
    def _get_file_stream(self, *args, **kwargs):
        return BytesIO()


def create_app(config=None):
    app = Flask(__name__)
    app.request_class = MemoryRequest
    app.register_blueprint(history)
    app.config.from_mapping(
        MAX_CONTENT_LENGTH=LIMIT + 16 * 1024,
        MAX_FORM_PARTS=2,
        PUBLIC_DEMO=os.getenv("PUBLIC_DEMO") == "1",
        PAGES_ORIGIN=os.getenv("PAGES_ORIGIN", "").rstrip("/"),
        GEMINI_HOURLY_LIMIT=int(os.getenv("GEMINI_HOURLY_LIMIT", "30")),
        HISTORY_PATH=os.getenv("HISTORY_PATH") or os.path.join(app.instance_path, "projects.sqlite3"),
        SECURE_COOKIE=os.getenv("SECURE_COOKIE") == "1",
        GEMINI_API_KEY=os.getenv("GEMINI_API_KEY", "").strip().removeprefix(
            "GEMINI_API_KEY=").strip().strip("\"'“”").strip(),
        GEMINI_MODEL=os.getenv("GEMINI_MODEL") or "gemini-3.1-flash-lite",
    )
    if config:
        app.config.update(config)
    if app.config["PUBLIC_DEMO"]:
        app.config["GEMINI_API_KEY"] = ""

    calls = deque()
    call_lock = Lock()

    def from_pages():
        return (request.endpoint in {"analysis", "capabilities"} and
                bool(app.config["PAGES_ORIGIN"]) and
                request.headers.get("Origin") == app.config["PAGES_ORIGIN"])

    @app.before_request
    def limit_request():
        if request.endpoint != "upload":
            request.max_content_length = 640 * 1024 if request.endpoint in ("history.save", "pdf") else 96 * 1024
        if (request.method in ("POST", "DELETE") and request.headers.get("Sec-Fetch-Site") == "cross-site"
                and not from_pages()):
            return jsonify(error="Use the request form on this site."), 403

    @app.after_request
    def protect(response):
        if from_pages():
            response.headers["Access-Control-Allow-Origin"] = app.config["PAGES_ORIGIN"]
            response.headers["Access-Control-Allow-Headers"] = "Content-Type"
            response.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
            response.vary.add("Origin")
        response.headers.update({
            "Content-Security-Policy": (
                "default-src 'self'; base-uri 'none'; object-src 'none'; "
                "frame-ancestors 'none'; form-action 'self'"
            ),
            "X-Content-Type-Options": "nosniff",
            "Referrer-Policy": "no-referrer",
            "Cache-Control": "no-store",
        })
        return response

    @app.get("/")
    def index():
        return render_template("index.html", enabled=bool(app.config["GEMINI_API_KEY"]),
                               demo=app.config["PUBLIC_DEMO"], topics=TOPICS)

    @app.get("/health")
    def health():
        return {"status": "ok"}

    @app.get("/api/capabilities")
    def capabilities():
        return {"app": "BriefReady-AI", "gemini": bool(app.config["GEMINI_API_KEY"])}

    @app.errorhandler(413)
    def too_large(_):
        return jsonify(error="Request too large. Files must be at most 2 MB."), 413

    @app.post("/api/upload")
    def upload():
        files = list(request.files.items(multi=True))
        if len(files) != 1 or files[0][0] != "file" or request.form:
            return jsonify(error="Select one TXT, PDF or DOCX."), 400
        try:
            return jsonify(text=read_upload(files[0][1]))
        except InvalidDocument as exc:
            return jsonify(error=str(exc)), 400

    @app.post("/api/pdf")
    def pdf():
        try:
            data = Export.model_validate(request.get_json(silent=True))
            document = render_pdf(data)
        except ValidationError:
            return jsonify(error="Enter a valid brief of up to 128,000 characters."), 400
        except ValueError as exc:
            return jsonify(error=str(exc)), 400
        return send_file(BytesIO(document), mimetype="application/pdf", as_attachment=True,
                         download_name="BriefReady-project-brief.pdf")

    @app.post("/api/analyze")
    def analysis():
        if not request.is_json:
            return jsonify(error="Send JSON data."), 415
        try:
            data = AnalysisRequest.model_validate(request.get_json(silent=True))
        except ValidationError:
            return jsonify(error="Enter 3–8,000 characters and keep each answer under 701 characters."), 400
        if data.mode == "gemini" and not app.config["GEMINI_API_KEY"]:
            return jsonify(error="Gemini is not configured. Choose Local rules or set GEMINI_API_KEY."), 503
        if data.mode == "gemini" and data.receipt is None:
            with call_lock:
                now = monotonic()
                while calls and calls[0] <= now - 3600:
                    calls.popleft()
                if len(calls) >= app.config["GEMINI_HOURLY_LIMIT"]:
                    return jsonify(error="Demo limit reached. Use Local rules or try later."), 429
                calls.append(now)
        try:
            return jsonify(analyze(data, app.config))
        except AnalysisError as exc:
            return jsonify(error=str(exc)), exc.status

    return app
