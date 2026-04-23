"""
Threat Detection API — Hybrid ML + LLM + Blockchain
Wraps the existing ML classifier, adds Google Gemini LLM analysis,
and connects to the Node resolver for on-chain domain lookups.

ENV vars
--------
GEMINI_API_KEY        – Required for LLM mode (Google Generative AI)
BLOCKCHAIN_API_URL    – Node resolver URL (default http://localhost:3000)
ML_API_URL            – Existing ML API URL (default http://localhost:5000)
FLASK_PORT            – Port for this API (default 5001)
"""

import os
import re
import json
import logging
import traceback
from datetime import datetime

import requests
from flask import Flask, request, jsonify
from flask_cors import CORS
from dotenv import load_dotenv

load_dotenv()

# ── App setup ────────────────────────────────────────────────────────────
app = Flask(__name__)
CORS(app)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger(__name__)

# ── Configuration ────────────────────────────────────────────────────────
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
BLOCKCHAIN_API_URL = os.getenv("BLOCKCHAIN_API_URL", "http://localhost:3000")
ML_API_URL = os.getenv("ML_API_URL", "http://localhost:5000")
FLASK_PORT = int(os.getenv("FLASK_PORT", "5001"))

# ── Gemini client (lazy) ────────────────────────────────────────────────
_gemini_client = None
GEMINI_MODEL = "gemini-3-flash-preview"

def _get_gemini_client():
    global _gemini_client
    if _gemini_client is not None:
        return _gemini_client
    if not GEMINI_API_KEY:
        return None
    try:
        from google import genai
        _gemini_client = genai.Client(api_key=GEMINI_API_KEY)
        logger.info(f"✅ Gemini client initialised (model={GEMINI_MODEL})")
        return _gemini_client
    except Exception as e:
        logger.error(f"Gemini init failed: {e}")
        return None


# ═══════════════════════════════════════════════════════════════════════
#   ML WRAPPER — calls the existing /predict endpoint on port 5000
# ═══════════════════════════════════════════════════════════════════════

def _ml_classify(domain: str) -> dict | None:
    """Call the existing ML API and normalise the response."""
    url_to_check = domain if "://" in domain else f"http://{domain}"
    try:
        resp = requests.post(
            f"{ML_API_URL}/predict",
            json={"url": url_to_check},
            timeout=10,
        )
        if resp.status_code != 200:
            logger.warning(f"ML API returned {resp.status_code}")
            return None
        data = resp.json()
        # Normalise status to title-case (Safe / Suspicious / Malicious)
        raw_status = (data.get("status") or "").lower()
        status_map = {"safe": "Safe", "suspicious": "Suspicious", "malicious": "Malicious"}
        status = status_map.get(raw_status, "Suspicious")
        confidence_val = data.get("confidence", 0)
        if confidence_val >= 0.80:
            conf_label = "High"
        elif confidence_val >= 0.55:
            conf_label = "Medium"
        else:
            conf_label = "Low"
        return {
            "status": status,
            "confidence": conf_label,
            "confidence_score": round(confidence_val, 4),
            "prediction": data.get("prediction", "unknown"),
            "reason": f"ML model classified as {data.get('prediction','unknown')} "
                      f"with {confidence_val:.1%} confidence.",
            "indicators": [],
            "ai_model": "ML (Neural Network)",
        }
    except Exception as e:
        logger.error(f"ML API error: {e}")
        return None


# ═══════════════════════════════════════════════════════════════════════
#   LLM ANALYSIS — Google Gemini
# ═══════════════════════════════════════════════════════════════════════

_LLM_PROMPT = """You are a cybersecurity threat intelligence analyst.
Analyse the following domain name and determine if it is Safe, Suspicious, or Malicious.

Domain: {domain}

Respond with JSON ONLY (no markdown, no explanation outside the JSON):
{{
  "status": "Safe|Suspicious|Malicious",
  "confidence": "High|Medium|Low",
  "reason": "1-2 sentences explaining your assessment",
  "indicators": ["list", "of", "threat", "indicators"]
}}
"""


def _parse_llm_json(text: str) -> dict | None:
    """Robustly extract JSON from LLM output (strip markdown fences etc)."""
    # Strip markdown code fences
    cleaned = re.sub(r"```(?:json)?", "", text).strip().rstrip("`").strip()
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        pass
    # Try to find JSON object in text
    m = re.search(r"\{.*\}", cleaned, re.DOTALL)
    if m:
        try:
            return json.loads(m.group())
        except json.JSONDecodeError:
            pass
    # Fallback: extract status from plain text
    lower = text.lower()
    if "malicious" in lower:
        status = "Malicious"
    elif "suspicious" in lower:
        status = "Suspicious"
    else:
        status = "Safe"
    return {
        "status": status,
        "confidence": "Low",
        "reason": "LLM response could not be parsed as structured JSON.",
        "indicators": [],
    }


def _llm_classify(domain: str) -> dict | None:
    """Classify a domain using Google Gemini."""
    client = _get_gemini_client()
    if client is None:
        return None
    try:
        prompt = _LLM_PROMPT.format(domain=domain)
        response = client.models.generate_content(
            model=GEMINI_MODEL,
            contents=prompt,
        )
        text = response.text
        parsed = _parse_llm_json(text)
        if parsed:
            parsed["ai_model"] = "LLM (Google Gemini)"
            return parsed
        return None
    except Exception as e:
        logger.error(f"Gemini error: {e}")
        return None


# ═══════════════════════════════════════════════════════════════════════
#   HYBRID CONSENSUS
# ═══════════════════════════════════════════════════════════════════════

_STATUS_RANK = {"Malicious": 3, "Suspicious": 2, "Safe": 1}


def _hybrid(ml: dict | None, llm: dict | None) -> dict:
    """Merge ML and LLM results into a single verdict.

    Deterministic consensus policy:
    ┌────────────────────────────────────────┬──────────────┬────────────┐
    │ Condition                              │ Final Label  │ Confidence │
    ├────────────────────────────────────────┼──────────────┼────────────┤
    │ ML == LLM                              │ agreed class │ High       │
    │ Disagreement – either flags malicious  │ Malicious    │ Medium     │
    │ Either flags suspicious / defacement   │ Suspicious   │ Medium     │
    │ Else                                   │ Benign       │ Low        │
    └────────────────────────────────────────┴──────────────┴────────────┘
    """
    if ml and llm:
        ml_status = ml.get("status", "Safe")
        llm_status = llm.get("status", "Safe")

        if ml_status == llm_status:
            # ── Agreement → High confidence ──
            status = ml_status
            confidence = "High"
        elif ml_status == "Malicious" or llm_status == "Malicious":
            # ── Either flags malicious → Malicious, Medium ──
            status = "Malicious"
            confidence = "Medium"
        elif ml_status in ("Suspicious", "Defacement") or llm_status in ("Suspicious", "Defacement"):
            # ── Either flags suspicious / defacement → Suspicious, Medium ──
            status = "Suspicious"
            confidence = "Medium"
        else:
            # ── Else → Benign, Low ──
            status = "Benign"
            confidence = "Low"

        # Merge indicators
        indicators = list(set((ml.get("indicators") or []) + (llm.get("indicators") or [])))
        reason = llm.get("reason") or ml.get("reason") or ""
        return {
            "status": status,
            "confidence": confidence,
            "reason": reason,
            "indicators": indicators,
            "ai_model": "Hybrid (ML + LLM)",
            "ml_prediction": ml,
            "llm_prediction": llm,
        }
    if ml:
        return ml
    if llm:
        return llm
    return {
        "status": "Suspicious",
        "confidence": "Low",
        "reason": "Neither ML nor LLM analysis available.",
        "indicators": [],
        "ai_model": "None",
    }


# ═══════════════════════════════════════════════════════════════════════
#   BLOCKCHAIN LOOKUP
# ═══════════════════════════════════════════════════════════════════════

def _blockchain_resolve(domain: str) -> dict | None:
    try:
        resp = requests.get(
            f"{BLOCKCHAIN_API_URL}/resolve/{domain}",
            timeout=5,
        )
        if resp.status_code == 200:
            return resp.json()
        return None
    except Exception as e:
        logger.warning(f"Blockchain resolve error: {e}")
        return None


# ═══════════════════════════════════════════════════════════════════════
#   ROUTES
# ═══════════════════════════════════════════════════════════════════════

@app.route("/", methods=["GET"])
def index():
    return jsonify({
        "service": "Threat Detection API (Hybrid ML + LLM + Blockchain)",
        "version": "1.0.0",
        "endpoints": {
            "GET  /":               "This documentation",
            "GET  /health":         "Health & connectivity status",
            "POST /check":          "Threat analysis for a domain  {domain}",
            "POST /resolve":        "Blockchain resolve + threat analysis  {domain}",
            "GET  /resolve/<domain>":"Convenience GET for /resolve",
        },
        "ai_models": [
            "ML Neural Network (existing, port 5000)",
            "Google Gemini LLM (if GEMINI_API_KEY set)",
        ],
    })


@app.route("/health", methods=["GET"])
def health():
    # Check blockchain API
    bc_status = "unavailable"
    try:
        r = requests.get(f"{BLOCKCHAIN_API_URL}/health", timeout=3)
        if r.status_code == 200:
            bc_status = "connected"
    except Exception:
        pass

    # Check ML API
    ml_status = "unavailable"
    try:
        r = requests.get(f"{ML_API_URL}/health", timeout=3)
        if r.status_code == 200:
            ml_status = "connected"
    except Exception:
        pass

    return jsonify({
        "status": "ok",
        "timestamp": datetime.now().isoformat(),
        "blockchain_api": bc_status,
        "ml_api": ml_status,
        "gemini_api": "configured" if GEMINI_API_KEY else "not_configured",
    })


@app.route("/check", methods=["POST"])
def check():
    """Run ML + LLM threat analysis on a domain."""
    data = request.get_json(force=True, silent=True) or {}
    domain = (data.get("domain") or "").strip()
    if not domain:
        return jsonify({"error": "domain is required"}), 400

    ml_result = _ml_classify(domain)
    llm_result = _llm_classify(domain)
    verdict = _hybrid(ml_result, llm_result)

    return jsonify({
        "domain": domain,
        "threat_analysis": verdict,
        "timestamp": datetime.now().isoformat(),
    })


@app.route("/resolve", methods=["POST"])
def resolve_post():
    """Blockchain resolve + threat analysis."""
    data = request.get_json(force=True, silent=True) or {}
    domain = (data.get("domain") or "").strip()
    if not domain:
        return jsonify({"error": "domain is required"}), 400
    return _do_resolve(domain)


@app.route("/resolve/<path:domain>", methods=["GET"])
def resolve_get(domain):
    """Convenience GET endpoint."""
    return _do_resolve(domain.strip())


def _do_resolve(domain: str):
    bc = _blockchain_resolve(domain)
    ml_result = _ml_classify(domain)
    llm_result = _llm_classify(domain)
    verdict = _hybrid(ml_result, llm_result)

    summary_status = verdict.get("status", "Unknown")
    bc_exists = bc.get("exists", False) if bc else False

    return jsonify({
        "domain": domain,
        "blockchain": bc or {"exists": False, "error": "Blockchain API unavailable"},
        "threat_analysis": verdict,
        "summary": {
            "registered_on_chain": bc_exists,
            "threat_status": summary_status,
            "ai_model": verdict.get("ai_model", "Unknown"),
        },
        "timestamp": datetime.now().isoformat(),
    })


# ═══════════════════════════════════════════════════════════════════════
#   MAIN
# ═══════════════════════════════════════════════════════════════════════

if __name__ == "__main__":
    print("=" * 60)
    print("  THREAT DETECTION API — Hybrid ML + LLM + Blockchain")
    print("=" * 60)
    print(f"  ML API:         {ML_API_URL}")
    print(f"  Blockchain API: {BLOCKCHAIN_API_URL}")
    print(f"  Gemini:         {'configured' if GEMINI_API_KEY else 'NOT configured (set GEMINI_API_KEY)'}")
    print(f"  Port:           {FLASK_PORT}")
    print("=" * 60)
    app.run(host="0.0.0.0", port=FLASK_PORT, debug=False)
