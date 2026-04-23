# 🚀 Setup Guide — Blockchain + LLM + ML Full Stack

> **Architecture**: Solidity smart-contract (Hardhat) → Node resolver API → Python threat-detection API (ML + Gemini LLM) → Chrome extension

---

## Architecture Diagram

```
┌──────────────────────────────────────────────────────────────┐
│                    Chrome Extension (UI)                      │
│  popup.js  →  ML result  |  AI Explanation  |  On-chain Record│
└────────┬──────────────────────┬────────────────────┬─────────┘
         │                      │                    │
         ▼                      ▼                    ▼
  ┌──────────────┐   ┌───────────────────┐   ┌──────────────┐
  │  ML API      │   │ Threat Detection  │   │ Resolver API │
  │  Flask:5000  │   │ Flask:5001        │   │ Express:3000 │
  │  (scikit-    │   │ (ML + Gemini LLM  │   │ (ethers v6)  │
  │   learn MLP) │   │  + Blockchain)    │   │              │
  └──────────────┘   └────────┬──────────┘   └──────┬───────┘
                              │                     │
                              ▼                     ▼
                     ┌──────────────────────────────────┐
                     │    Hardhat Local Blockchain       │
                     │    DomainRegistry.sol  :8545      │
                     └──────────────────────────────────┘
```

| Service             | Port   | Stack                          |
|---------------------|--------|--------------------------------|
| Hardhat Node        | `8545` | Solidity 0.8.20, Hardhat       |
| Resolver API        | `3000` | Node.js, Express, ethers v6    |
| ML API (existing)   | `5000` | Python, Flask, scikit-learn     |
| Threat Detection API| `5001` | Python, Flask, Gemini, requests |

---

## Prerequisites

| Tool | Version | Install |
|------|---------|---------|
| Node.js | ≥ 18 | `brew install node` or [nodejs.org](https://nodejs.org) |
| Python | ≥ 3.9 | System or `brew install python` |
| pip | latest | `python -m pip install --upgrade pip` |
| Chrome | any | For the extension |

---

## 1️⃣ Quick Start (one command)

```bash
# From the ProMajor-ML/ root
chmod +x start-all-services.sh
./start-all-services.sh
```

This will:
1. `npm install` (once)
2. Compile the Solidity contract
3. Start a local Hardhat node on **:8545**
4. Deploy `DomainRegistry` and save the address
5. Start the Node **Resolver API** on **:3000**
6. Start the existing **ML API** on **:5000**
7. Start the **Threat Detection API** on **:5001**

Press **Ctrl+C** to stop everything.

---

## 2️⃣ Step-by-step (manual)

### A. Install Node dependencies

```bash
cd ProMajor-ML
npm install
```

### B. Compile & deploy

```bash
# Terminal 1 — local blockchain
npx hardhat node

# Terminal 2 — compile + deploy
npx hardhat compile
npx hardhat run scripts/deploy.js --network localhost
# → Prints the REGISTRY_ADDRESS and writes deployed-address.txt
```

### C. Start the Resolver API

```bash
node scripts/resolver-server.js
# → http://localhost:3000
```

### D. Start the ML API (existing)

```bash
cd src
python app.py
# → http://localhost:5000
```

### E. Start the Threat Detection API

```bash
cd threat-detection
pip install -r requirements.txt
cp .env.example .env        # ← edit to add your GEMINI_API_KEY
python app.py
# → http://localhost:5001
```

### F. Load the Chrome Extension

1. Open `chrome://extensions`
2. Toggle **Developer mode** (top right)
3. Click **Load unpacked** → select the `extension/` folder
4. Open any web page and click the ShieldGuard icon

---

## 3️⃣ Environment Variables

Create a `.env` in the project root (or in `threat-detection/`):

```env
# Google Gemini (LLM analysis)
GEMINI_API_KEY=your_key_here

# Blockchain
RPC_URL=http://127.0.0.1:8545
PRIVATE_KEY=0xac0974bec39a17e36ba4a6b4d238ff944bacb478cbed5efcae784d7bf4f2ff80
```

---

## 4️⃣ Verification (curl examples)

### Blockchain health
```bash
curl http://localhost:3000/health
# {"status":"ok","chainId":31337,"rpcUrl":"http://127.0.0.1:8545","registry":"0x..."}
```

### Register a domain on-chain
```bash
curl -X POST http://localhost:3000/register \
  -H 'Content-Type: application/json' \
  -d '{"domain":"example.eth","ip":"192.168.1.1","ttl":3600}'
# {"success":true,"txHash":"0x...","domain":"example.eth","ip":"192.168.1.1","ttl":3600}
```

### Resolve a domain
```bash
curl http://localhost:3000/resolve/example.eth
# {"domain":"example.eth","owner":"0xf39...","ip":"192.168.1.1","ttl":3600,"registeredAt":1707400000,"exists":true}
```

### Threat Detection health
```bash
curl http://localhost:5001/health
# {"status":"ok","blockchain_api":"connected","ml_api":"connected","gemini_api":"configured"}
```

### Threat check (ML + LLM hybrid)
```bash
curl -X POST http://localhost:5001/check \
  -H 'Content-Type: application/json' \
  -d '{"domain":"paypal-login.xyz"}'
# {
#   "domain": "paypal-login.xyz",
#   "threat_analysis": {
#     "status": "Malicious",
#     "confidence": "High",
#     "reason": "Domain mimics PayPal to harvest credentials...",
#     "indicators": ["brand-impersonation","suspicious-tld",...],
#     "ai_model": "Hybrid (ML + LLM)",
#     "ml_prediction": {...},
#     "llm_prediction": {...}
#   }
# }
```

### Blockchain resolve + threat analysis
```bash
curl -X POST http://localhost:5001/resolve \
  -H 'Content-Type: application/json' \
  -d '{"domain":"example.eth"}'
# {
#   "domain": "example.eth",
#   "blockchain": {"exists":true,"owner":"0x...","ip":"192.168.1.1",...},
#   "threat_analysis": {...},
#   "summary": {"registered_on_chain":true,"threat_status":"Safe","ai_model":"Hybrid (ML + LLM)"}
# }
```

### Demo scripts (optional)
```bash
npm run demo:register     # registers example.eth
npm run demo:resolve      # resolves example.eth
npm run demo:update       # updates IP
npm run demo:transfer     # transfers ownership
npm run demo:revoke       # deletes record
```

---

## 5️⃣ Project Structure (new files)

```
ProMajor-ML/
├── contracts/
│   └── DomainRegistry.sol          # Solidity smart contract
├── scripts/
│   ├── deploy.js                   # Hardhat deploy script
│   ├── resolver-server.js          # Express + ethers v6 resolver API
│   ├── demo-register.js            # CLI demo scripts
│   ├── demo-resolve.js
│   ├── demo-update.js
│   ├── demo-transfer.js
│   └── demo-revoke.js
├── threat-detection/
│   ├── app.py                      # Flask API (ML + LLM + Blockchain)
│   ├── requirements.txt
│   ├── .env.example
│   └── README.md
├── src/
│   ├── app.py                      # ML API (port 5000, existing)
│   ├── feature_extractor.py        # URL feature extraction (80 features)
│   └── train_model.py              # Model training pipeline
├── extension/                      # Updated popup (AI + Blockchain panels)
│   ├── manifest.json               # Chrome MV3 manifest
│   ├── popup.html
│   ├── scripts/
│   │   ├── popup.js                # Extension logic + API calls
│   │   ├── background.js           # Service worker
│   │   └── content.js              # Content script
│   └── styles/
│       ├── popup.css               # Popup styling
│       └── content.css             # Content styles
├── models/                         # Trained ML model artifacts (.pkl)
├── hardhat.config.js
├── package.json
├── requirements.txt                # Python ML dependencies
├── start-all-services.sh           # One-click launcher
├── .env.example                    # Root env template
└── SETUP_GUIDE.md                  # ← you are here
```

---

## 6️⃣ Troubleshooting

| Symptom | Fix |
|---------|-----|
| `REGISTRY_ADDRESS not set` | Run `npx hardhat run scripts/deploy.js --network localhost` first |
| `ABI not found` | Run `npx hardhat compile` first |
| Gemini returns nothing | Make sure `GEMINI_API_KEY` is set and valid |
| Extension shows "API Offline" | Ensure ML API is running on port 5000 |
| Extension shows "Threat API unavailable" | Ensure threat-detection API is running on port 5001 |
| Extension shows "Blockchain API unavailable" | Ensure resolver + Hardhat node are running |

---

## 7️⃣ API Endpoints Summary

### ML API (`:5000`)
| Method | Endpoint        | Description                  |
|--------|----------------|------------------------------|
| GET    | `/health`       | Health check                 |
| POST   | `/predict`      | Predict single URL           |
| POST   | `/batch_predict`| Predict multiple URLs        |
| GET    | `/stats`        | Model statistics             |

### Resolver API (`:3000`)
| Method | Endpoint            | Description                |
|--------|---------------------|----------------------------|
| GET    | `/health`           | Health + chain info         |
| GET    | `/resolve/:domain`  | Lookup domain on-chain      |
| POST   | `/register`         | Register domain             |
| POST   | `/update`           | Update domain IP/TTL        |
| POST   | `/transfer`         | Transfer domain ownership   |
| POST   | `/revoke`           | Revoke domain               |

### Threat Detection API (`:5001`)
| Method | Endpoint            | Description                      |
|--------|---------------------|----------------------------------|
| GET    | `/health`           | Health + connected services      |
| POST   | `/check`            | ML + LLM threat analysis         |
| POST   | `/resolve`          | Combined blockchain + threat     |
| GET    | `/resolve/:domain`  | Same as POST (convenience)       |
