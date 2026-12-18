from flask import Flask, jsonify

try:
    from main import app
except Exception as error:
    app = Flask(__name__)

    @app.get("/health")
    @app.get("/api/health")
    def fallback_health():
        return jsonify({
            "status": "degraded",
            "service": "PerfumeMatch API",
            "ai_ready": False,
            "error": type(error).__name__,
        }), 503
