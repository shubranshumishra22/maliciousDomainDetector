# Threat Detection API

Hybrid **ML + LLM + Blockchain** threat analysis service.

## Quick Start

```bash
cd threat-detection
pip install -r requirements.txt
cp .env.example .env          # edit to add your GEMINI_API_KEY
python app.py                 # starts on port 5001
```

## Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/` | API documentation |
| GET | `/health` | Connectivity status (blockchain, ML, Gemini) |
| POST | `/check` | `{"domain":"example.com"}` → threat analysis |
| POST | `/resolve` | `{"domain":"example.eth"}` → blockchain + threat |
| GET | `/resolve/<domain>` | Convenience GET mirror of POST /resolve |

## How it works

1. **ML** — forwards to the existing classifier (`POST /predict` on port 5000)
2. **LLM** — sends the domain to Google Gemini for a structured threat assessment
3. **Hybrid consensus** — if both agree → High confidence; if they disagree the more severe verdict wins
4. **Blockchain** — optionally resolves the domain's on-chain record via the Node resolver

## Sample curl

```bash
# Threat check
curl -s -X POST http://localhost:5001/check \
  -H 'Content-Type: application/json' \
  -d '{"domain":"paypal-login.xyz"}' | python -m json.tool

# Blockchain resolve + threat
curl -s -X POST http://localhost:5001/resolve \
  -H 'Content-Type: application/json' \
  -d '{"domain":"example.eth"}' | python -m json.tool
```
