"""Consent-only SQLite snapshots, scoped by a random, HttpOnly browser token."""

from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
import re
import secrets
import sqlite3

from flask import Blueprint, current_app, jsonify, request
from pydantic import ValidationError

from .engine import analyze
from .gemini import AnalysisError
from .schema import Snapshot

history = Blueprint("history", __name__, url_prefix="/api/history")
COOKIE = "briefready_owner"


def token():
    value = request.cookies.get(COOKIE, "")
    return value if re.fullmatch("[a-f0-9]{64}", value) else None


def owner(value):
    return sha256(value.encode()).hexdigest()


def database():
    path = Path(current_app.config["HISTORY_PATH"])
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path, timeout=3)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA secure_delete=ON")
    db.execute("""CREATE TABLE IF NOT EXISTS projects(
        id TEXT PRIMARY KEY, owner TEXT NOT NULL, title TEXT NOT NULL,
        saved TEXT DEFAULT CURRENT_TIMESTAMP, score INTEGER NOT NULL, payload TEXT NOT NULL
    )""")
    return db


@history.errorhandler(sqlite3.Error)
@history.errorhandler(OSError)
def storage_unavailable(_):
    return jsonify(error="History is unavailable. Download your brief to keep a copy."), 503


@history.get("")
def listing():
    if not token():
        return jsonify(projects=[])
    with closing(database()) as db:
        results = db.execute("SELECT id,title,saved,score FROM projects WHERE owner=? ORDER BY rowid DESC",
                             (owner(token()),))
        return jsonify(projects=[dict(row) for row in results])


@history.post("")
def save():
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict) or payload.get("consent") is not True:
        return jsonify(error="Explicit consent is required to save a project."), 400
    try:
        item = Snapshot.model_validate(payload)
    except ValidationError:
        return jsonify(error="Invalid project or title. Keep the title under 91 characters."), 400
    if item.input.mode == "gemini" and (not item.input.receipt or not current_app.config["GEMINI_API_KEY"]):
        return jsonify(error="Missing Gemini evidence. Download the brief instead."), 400
    try:
        result = analyze(item.input, current_app.config)
    except AnalysisError:
        return jsonify(error="Evidence could not be verified. Download your brief."), 400
    ids = {ev["id"] for r in result["rows"] for ev in r["evidence"]}
    tasks = {task["text"] for task in result["deliverables"]}
    if not set(item.approved) <= ids or not set(item.completed) <= tasks:
        return jsonify(error="The checklist or priority approvals are outdated."), 400
    browser = token() or secrets.token_hex(32)
    project = secrets.token_hex(16)
    record = item.model_dump()
    record["analysis"] = result
    with closing(database()) as db, db:
        db.execute("INSERT INTO projects(id,owner,title,score,payload) VALUES(?,?,?,?,?)",
                   (project, owner(browser), item.title, result["score"], json.dumps(record, ensure_ascii=False)))
    response = jsonify(id=project)
    response.set_cookie(COOKIE, browser, httponly=True, secure=current_app.config["SECURE_COOKIE"],
                        samesite="Strict", max_age=365 * 86400, path="/api/history")
    return response, 201


@history.route("/<project>", methods=["GET", "DELETE"])
def detail(project):
    if token():
        args = (project, owner(token()))
        with closing(database()) as db, db:
            if request.method == "DELETE":
                if db.execute("DELETE FROM projects WHERE id=? AND owner=?", args).rowcount:
                    return "", 204
            else:
                row = db.execute("SELECT payload FROM projects WHERE id=? AND owner=?", args).fetchone()
                if row:
                    return jsonify(json.loads(row["payload"]))
    return jsonify(error="Project not found for this browser."), 404
