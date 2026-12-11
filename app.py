import json
import logging
import time
import uuid

from flask import Flask, g, jsonify, request
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST

app = Flask(__name__)

# ---------- Logs estruturados (pilar 2) ----------
class JsonFormatter(logging.Formatter):
    def format(self, record):
        return json.dumps({
            "time": self.formatTime(record),
            "level": record.levelname,
            "msg": record.getMessage(),
            "request_id": getattr(g, "request_id", None) if g else None,
        })

handler = logging.StreamHandler()
handler.setFormatter(JsonFormatter())
app.logger.handlers = [handler]
app.logger.setLevel(logging.INFO)

# ---------- Métricas (pilar 1) ----------
REQUESTS = Counter("app_requests_total", "Total de requisições", ["endpoint", "status"])
LATENCY = Histogram("app_request_seconds", "Tempo de resposta", ["endpoint"])

@app.before_request
def antes():
    g.inicio = time.time()
    g.request_id = request.headers.get("X-Request-ID", str(uuid.uuid4())[:8])

@app.after_request
def depois(resp):
    if request.path != "/metrics":
        REQUESTS.labels(request.path, resp.status_code).inc()
        LATENCY.labels(request.path).observe(time.time() - g.inicio)
        app.logger.info(f"{request.method} {request.path} -> {resp.status_code}")
    resp.headers["X-Request-ID"] = g.request_id
    return resp

# ---------- Rotas ----------
@app.route("/")
def home():
    return jsonify(mensagem="Olá, DevOps!", versao="v1")

@app.route("/health")
def health():
    return jsonify(status="ok")

@app.route("/erro")
def erro():
    app.logger.error("Erro proposital para teste de observabilidade")
    return jsonify(erro="falha simulada"), 500

@app.route("/metrics")
def metrics():
    return generate_latest(), 200, {"Content-Type": CONTENT_TYPE_LATEST}

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000)