"""حسابات المستخدمين، التفضيلات، التقييم، الـ Feedback، ولوحة الأدمن."""
import hashlib
import os
import secrets
import uuid
import time
from datetime import datetime, timedelta, timezone
from functools import wraps

import firebase_admin
from firebase_admin import firestore
from flask import g, jsonify, request
from google.api_core.exceptions import AlreadyExists
from itsdangerous import BadData, URLSafeTimedSerializer
from werkzeug.security import check_password_hash, generate_password_hash

from data_source import (
    CACHE_FILE,
    apply_perfume_mutation,
    get_firebase_credential,
)


def init_features(app, m):  # m = موديول main.py
    if os.environ.get("USE_FIREBASE", "1") != "1":
        app.config["FIREBASE_READY"] = False
        app.config["FIREBASE_ERROR"] = None
        @app.get("/api/auth/status")
        def auth_status_disabled():
            return jsonify({"message": "Authentication disabled"}), 503

        return

    db_state = {"client": None, "user_cache": {}, "quota_block_until": 0}

    def quota_reset_text():
        now = datetime.now(timezone.utc)
        pacific = now.astimezone(timezone(timedelta(hours=-8)))
        reset = pacific.replace(hour=0, minute=0, second=0, microsecond=0)
        if reset <= pacific:
            reset += timedelta(days=1)
        utc_reset = reset.astimezone(timezone.utc)
        return utc_reset.isoformat(timespec="minutes")

    def quota_reset_timestamp():
        now = datetime.now(timezone.utc)
        pacific = now.astimezone(timezone(timedelta(hours=-8)))
        reset = pacific.replace(hour=0, minute=0, second=0, microsecond=0)
        if reset <= pacific:
            reset += timedelta(days=1)
        return reset.astimezone(timezone.utc).timestamp()

    def is_quota_error(error):
        return (
            error.__class__.__name__ == "ResourceExhausted"
            or getattr(error, "code", lambda: None)() == "resource-exhausted"
            or "quota" in str(error).lower()
        )

    def get_db():
        if db_state["quota_block_until"] > time.time():
            raise RuntimeError("Firestore daily quota exhausted")
        if db_state["client"] is not None:
            return db_state["client"]
        try:
            if not firebase_admin._apps:
                firebase_admin.initialize_app(get_firebase_credential())
            db_state["client"] = firestore.client()
            app.config["FIREBASE_READY"] = True
            app.config["FIREBASE_ERROR"] = None
            return db_state["client"]
        except Exception as error:
            app.config["FIREBASE_READY"] = False
            app.config["FIREBASE_ERROR"] = type(error).__name__
            if is_quota_error(error):
                db_state["quota_block_until"] = quota_reset_timestamp()
            raise RuntimeError("Firebase unavailable") from error

    class LazyFirestore:
        def collection(self, name):
            return get_db().collection(name)

    db = LazyFirestore()

    @app.get("/api/auth/status")
    def auth_status():
        try:
            get_db()
            return jsonify({"status": "ready"})
        except RuntimeError as error:
            return jsonify({"message": str(error)}), 503

    @app.get("/api/firebase/status")
    def firebase_status():
        try:
            get_db()
            app.config["FIREBASE_READY"] = True
            app.config["FIREBASE_ERROR"] = None
            return jsonify({"status": "ready"})
        except Exception as error:
            return firestore_error(error)

    admins = {e.strip().lower() for e in os.environ.get("ADMIN_EMAILS", "").split(",") if e.strip()}
    perfume_col = os.environ.get("FIRESTORE_COLLECTION", "perfumes")

    secret_key = os.environ.get("SECRET_KEY")
    if not secret_key:
        secret_key = secrets.token_hex(32)
    signer = URLSafeTimedSerializer(secret_key)

    def login_required(admin=False):
        def wrap(view):
            @wraps(view)
            def inner(*args, **kwargs):
                token = request.headers.get("Authorization", "").removeprefix("Bearer ")
                try:
                    g.user = signer.loads(token, max_age=7 * 24 * 3600)
                except BadData:
                    return jsonify({"message": "Login required"}), 401
                g.admin = g.user["email"] in admins
                if admin and not g.admin:
                    return jsonify({"message": "Admins only"}), 403
                return view(*args, **kwargs)
            return inner
        return wrap

    def body():
        return request.get_json(silent=True) or {}

    def user_doc():
        return db.collection("users").document(g.user["uid"])

    def rebuild():
        CACHE_FILE.unlink(missing_ok=True)

    def credentials_from_request():
        email = str(body().get("email", "")).strip().lower()[:200]
        password = str(body().get("password", ""))[:200]
        uid = hashlib.sha256(email.encode()).hexdigest()
        return email, password, uid

    def session(uid, email):
        token = signer.dumps({"uid": uid, "email": email})
        return jsonify({"token": token, "email": email, "admin": email in admins})

    def firestore_error(error):
        app.config["FIREBASE_ERROR"] = type(error).__name__
        app.config["FIREBASE_READY"] = False
        if is_quota_error(error):
            db_state["quota_block_until"] = quota_reset_timestamp()
            reset_at = quota_reset_text()
            print(f"[features] Firestore quota exhausted; retries paused until {reset_at}.")
            return jsonify({
                "message": "Login temporarily unavailable because the free Firestore quota is exhausted.",
                "retry_after": reset_at,
            }), 503
        print(f"[features] Firestore unavailable ({type(error).__name__}).")
        return jsonify({"message": "Firestore unavailable"}), 503

    @app.post("/api/auth/register")
    def register():
        email, password, uid = credentials_from_request()
        if "@" not in email or len(password) < 6:
            return jsonify({"message": "Invalid email or password"}), 400
        password_hash = generate_password_hash(password)
        try:
            db.collection("users").document(uid).create(
                {"email": email, "password": password_hash})
        except AlreadyExists:
            return jsonify({"message": "Email already registered"}), 409
        except Exception as error:
            return firestore_error(error)
        db_state["user_cache"][uid] = {
            "email": email,
            "password": password_hash,
        }
        return session(uid, email)

    @app.post("/api/auth/login")
    def login():
        email, password, uid = credentials_from_request()
        try:
            data = db_state["user_cache"].get(uid)
            if data is None:
                data = db.collection("users").document(uid).get().to_dict() or {}
                if data:
                    db_state["user_cache"][uid] = data
        except Exception as error:
            return firestore_error(error)
        if not data.get("password") or not check_password_hash(data["password"], password):
            return jsonify({"message": "Wrong email or password"}), 401
        return session(uid, email)

    @app.get("/api/me")
    @login_required()
    def me():
        try:
            data = user_doc().get().to_dict() or {}
        except Exception as error:
            return firestore_error(error)
        return jsonify({"admin": g.admin, "preferences": data.get("preferences")})

    @app.put("/api/me/preferences")
    @login_required()
    def save_preferences():
        keys = ("liked_notes", "disliked_notes", "season", "time", "occasion", "style", "extra", "gender")
        prefs = {k: str(body().get(k, ""))[:500] for k in keys}
        try:
            user_doc().set({"preferences": prefs}, merge=True)
        except Exception as error:
            return firestore_error(error)
        return jsonify({"message": "Saved"})

    @app.post("/api/me/react")
    @login_required()
    def react():
        d = body()
        if d.get("value") not in ("like", "dislike"):
            return jsonify({"message": "Bad value"}), 400
        key = f'{d.get("name", "")} - {d.get("house", "")}'[:200].replace("/", " ")
        try:
            user_doc().collection("reactions").document(key).set({"value": d["value"]})
        except Exception as error:
            return firestore_error(error)
        return jsonify({"message": "Saved"})

    @app.post("/api/feedback")
    @login_required()
    def send_feedback():
        text = str(body().get("text", "")).strip()[:1000]
        if not text:
            return jsonify({"message": "Empty feedback"}), 400
        try:
            db.collection("feedback").add({"text": text, "email": g.user.get("email", ""), "status": "pending"})
        except Exception as error:
            return firestore_error(error)
        return jsonify({"message": "Sent"})

    @app.get("/api/admin/feedback")
    @login_required(admin=True)
    def list_feedback():
        docs = db.collection("feedback").where("status", "==", "pending").stream()
        return jsonify([{"id": d.id, **d.to_dict()} for d in docs])

    @app.patch("/api/admin/feedback/<fid>")
    @login_required(admin=True)
    def review_feedback(fid):
        status = body().get("status")
        if status not in ("accepted", "rejected"):
            return jsonify({"message": "Bad status"}), 400
        db.collection("feedback").document(fid).update({"status": status})
        return jsonify({"message": "Updated"})

    @app.post("/api/admin/perfumes")
    @login_required(admin=True)
    def add_perfume():
        keys = ("name", "house", "notes", "family", "image_url", "gender")
        perfume = {k: str(body().get(k, "")).strip() for k in keys}
        if not (perfume["name"] and perfume["house"] and perfume["notes"]):
            return jsonify({"message": "Name, house and notes are required"}), 400
        from data_source import normalize_gender
        perfume["gender"] = normalize_gender(perfume["gender"])
        if not perfume["gender"]:
            return jsonify({"message": "Select fragrance gender"}), 400
        perfume["id"] = uuid.uuid4().hex
        try:
            db.collection(perfume_col).document(perfume["id"]).set(perfume)
        except Exception as error:
            return firestore_error(error)
        apply_perfume_mutation("add", perfume)
        m.perfumes.append(perfume)
        m.add_perfume_runtime(perfume)
        rebuild()
        return jsonify({"message": "Added"}), 201

    @app.delete("/api/admin/perfumes/<pid>")
    @login_required(admin=True)
    def delete_perfume(pid):
        if pid not in m.id_to_index:
            return jsonify({"message": "Perfume not found"}), 404
        try:
            db.collection(perfume_col).document(pid).delete()
        except Exception as error:
            return firestore_error(error)
        apply_perfume_mutation("delete", pid)
        m.perfumes.pop(m.id_to_index[pid])
        m.delete_perfume_runtime(pid)
        rebuild()
        return jsonify({"message": "Deleted"})

    # ---- كل الـ API محتاج تسجيل دخول (ما عدا التسجيل والدخول نفسهم) ----
    @app.before_request
    def require_login():
        path = request.path
        if (
            request.method == "OPTIONS"
            or not path.startswith("/api/")
            or path.startswith("/api/auth/")
            or path in ("/api/health", "/api/firebase/status")
        ):
            return None
        token = request.headers.get("Authorization", "").removeprefix("Bearer ")
        try:
            g.user = signer.loads(token, max_age=7 * 24 * 3600)
        except BadData:
            return jsonify({"message": "Login required"}), 401

    # ---- خطوة 3 في الـ Sequence: نخزن التفضيلات ونقرأها من Firebase قبل الترشيح ----
    original_recommend = app.view_functions["recommend"]

    def recommendation():
        keys = ("liked_notes", "disliked_notes", "season", "time", "occasion", "style", "extra", "gender")
        prefs = {k: str(body().get(k, ""))[:500] for k in keys}
        if any(prefs.values()):
            try:
                user_doc().set({"preferences": prefs}, merge=True)
                stored = user_doc().get().to_dict()["preferences"]
                request._cached_json = (stored, stored)  # المحرك يستخدم النسخة المخزنة
            except Exception as error:
                app.config["FIREBASE_ERROR"] = type(error).__name__
                app.config["FIREBASE_READY"] = False
                print(f"[features] Preference persistence unavailable ({type(error).__name__}); continuing recommendation.")
        return original_recommend()

    app.view_functions["recommend"] = recommendation
    app.add_url_rule("/api/recommendation", "recommendation", recommendation, methods=["POST"])

    @app.get("/api/perfume")
    def perfume_details():
        name, house = request.args.get("name"), request.args.get("house")
        for p in m.perfumes:
            if p["name"] == name and p["house"] == house:
                return jsonify(p)
        return jsonify({"message": "Perfume not found"}), 404