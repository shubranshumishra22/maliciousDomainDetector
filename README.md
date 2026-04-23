# 🛡️ Malicious Domain Detection System

## A Hybrid AI and Blockchain-Based Approach for Real-Time URL Classification

### 📋 Project Overview

This is an academic research project that implements a real-time malicious domain detection system using:
- **Neural Network (MLP)** for URL classification
- **Intelligent Feature Extraction** with fallback logic for missing components
- **Blockchain Integration** for domain reputation storage
- **REST API** for real-time inference

### 🎯 Key Features

✅ **80+ Lexical & Structural Features** extracted from URLs  
✅ **Smart Fallback Logic** handles missing URL components gracefully  
✅ **Real-Time Classification** via Flask API  
✅ **Confidence-Aware Predictions** with feature completeness scoring  
✅ **Blockchain Storage** for domain → IP mappings  
✅ **Production-Ready** API with logging and monitoring  

---

## 📂 Project Structure

```
ProMajor-ML/
├── src/
│   ├── feature_extractor.py    # Feature extraction with fallback logic
│   ├── train_model.py           # Neural network training pipeline
│   └── app.py                   # Flask API for real-time inference
├── blockchain/
│   └── domain_blockchain.py     # Blockchain implementation
├── models/                      # Trained model artifacts (generated)
├── logs/                        # API logs and predictions
├── config/
│   └── config.json             # System configuration
├── All.csv                      # Training dataset (~36K URLs)
├── requirements.txt             # Python dependencies
└── README.md                    # This file
```

---

## 🚀 Quick Start

### 1️⃣ Install Dependencies

```powershell
cd src
pip install -r ../requirements.txt
```

### 2️⃣ Train the Model

```powershell
python train_model.py
```

**Expected Output:**
- Trained neural network saved to `models/malicious_domain_model.pkl`
- Feature scaler saved to `models/scaler.pkl`
- Training statistics saved to `models/feature_stats.json`

### 3️⃣ Start the API Server

```powershell
python app.py
```

**Server will run on:** `http://localhost:5000`

### 4️⃣ Test the API

```powershell
# Health check
curl http://localhost:5000/health

# Predict single URL
curl -X POST http://localhost:5000/predict ^
  -H "Content-Type: application/json" ^
  -d "{\"url\": \"https://secure-paypal-verify.com/update/account\"}"
```

---

## 🔧 API Endpoints

### **POST** `/predict`

Classify a single URL in real-time.

**Request:**
```json
{
  "url": "https://example.com/path?query=value"
}
```

**Response:**
```json
{
  "domain": "example.com",
  "url": "https://example.com/path?query=value",
  "prediction": "phishing",
  "confidence": 0.9143,
  "feature_completeness": 0.8750,
  "status": "malicious",
  "timestamp": "2026-01-27T10:30:45.123456",
  "latency_ms": 45.3,
  "all_class_probabilities": {
    "benign": 0.0857,
    "phishing": 0.9143
  }
}
```

**Status Values:**
- `safe` - High confidence benign classification
- `suspicious` - Low confidence or incomplete features
- `malicious` - High confidence malicious classification

---

### **POST** `/batch_predict`

Classify multiple URLs (max 100 per request).

**Request:**
```json
{
  "urls": [
    "https://example1.com",
    "https://example2.com",
    "https://example3.com"
  ]
}
```

---

### **GET** `/health`

Health check endpoint.

**Response:**
```json
{
  "status": "healthy",
  "timestamp": "2026-01-27T10:30:45.123456",
  "model_loaded": true
}
```

---

### **GET** `/stats`

Get API statistics and performance metrics.

**Response:**
```json
{
  "total_predictions": 150,
  "average_confidence": 0.8234,
  "average_completeness": 0.8912,
  "average_latency_ms": 42.5,
  "status_distribution": {
    "safe": 120,
    "suspicious": 15,
    "malicious": 15
  }
}
```

---

## 🧠 Intelligent Feature Handling

### The Problem

Real-time URLs may not contain all features available during training:
- Missing query parameters
- No file extension
- Short or incomplete paths
- IP-based domains

### The Solution

**3-Tier Fallback Strategy:**

1. **Direct Computation** - Extract features when components are available
2. **Statistical Fallback** - Use training mean for missing components  
3. **Ratio Safety** - Zero-division protection for ratio features

**Feature Availability Tracking:**
```python
{
  'Querylength': True,           # Computed
  'pathLength': True,            # Computed
  'fileNameLen': False,          # No filename → fallback
  'Entropy_Filename': False,     # No filename → fallback
  'argPathRatio': False          # No query → fallback
}
```

**Completeness Score:**
```
completeness = (computed_features / total_features) * 100%
```

If completeness < 75% → Flag as `suspicious`

---

## 🔗 Blockchain Integration

The system maintains a blockchain for domain reputation:

```python
from blockchain.domain_blockchain import DomainBlockchain

bc = DomainBlockchain()

# Add domain record after classification
bc.add_domain_record(
    domain='malicious.com',
    ip_address='192.168.1.1',
    classification='phishing',
    confidence=0.95,
    metadata={'source': 'ml_model'}
)

# Query domain history
records = bc.query_domain('malicious.com')

# Check if domain should be blocked
is_blocked, classification, confidence = bc.is_domain_blocked('malicious.com')
```

**Blockchain Features:**
- Proof-of-Work consensus (simplified)
- SHA-256 hashing
- Integrity verification
- Persistent JSON storage

---

## 📊 Model Architecture

**Neural Network (MLP):**
```
Input Layer:  80 features
Hidden Layer 1: 128 neurons (ReLU)
Hidden Layer 2: 64 neurons (ReLU)
Hidden Layer 3: 32 neurons (ReLU)
Output Layer: N classes (Softmax)
```

**Training Configuration:**
- Optimizer: Adam
- Early Stopping: Enabled (validation split: 10%)
- Max Iterations: 500
- Batch Size: Auto

**Dataset:**
- Total Samples: ~36,000 URLs
- Features: 80 lexical/structural features
- Classes: Defacement, Phishing, Malware, Benign, etc.

---

## 🔐 Security Features

### Confidence Scoring
- **High Confidence** (≥ 65%): Trust prediction
- **Low Confidence** (< 65%): Flag for manual review

### Completeness Scoring
- **Complete** (≥ 75%): All key features extracted
- **Incomplete** (< 75%): Missing URL components

### Status Logic
```
if malicious_prediction AND high_confidence AND complete_features:
    status = "malicious"
elif low_confidence OR incomplete_features:
    status = "suspicious"
else:
    status = "safe"
```

---

## 📈 Performance Metrics

**Expected Performance:**
- Training Accuracy: ~95-98%
- Test Accuracy: ~90-94%
- Inference Latency: 30-50ms per URL
- Throughput: ~20-30 requests/second

**Logged Metrics:**
- Prediction latency (ms)
- Confidence scores
- Feature completeness
- Classification distribution

---

## 🧪 Testing

### Test Feature Extraction
```powershell
cd src
python feature_extractor.py
```

### Test Blockchain
```powershell
cd blockchain
python domain_blockchain.py
```

### Test API
```powershell
# Install requests
pip install requests

# Run test script
python test_api.py
```

---

## 📝 Example Usage

### Python Client

```python
import requests

# Predict URL
response = requests.post('http://localhost:5000/predict', json={
    'url': 'https://secure-bank-verify.com/login?redirect=evil.com'
})

result = response.json()
print(f"Classification: {result['prediction']}")
print(f"Confidence: {result['confidence']:.2%}")
print(f"Status: {result['status']}")

if result['status'] == 'malicious':
    print("⚠️ BLOCKED - Malicious URL detected!")
```

### Browser Extension (Concept)

```javascript
// Send URL to API before page load
fetch('http://localhost:5000/predict', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ url: window.location.href })
})
.then(res => res.json())
.then(data => {
    if (data.status === 'malicious') {
        alert('⚠️ Warning: This site may be malicious!');
        window.location.href = 'about:blank';
    }
});
```

---

## 🎓 Academic Context

**Project Title:**  
*A Hybrid AI and Blockchain-Based Approach for Real-Time Malicious Domain Detection*

**Key Contributions:**
1. Intelligent feature extraction with fallback logic
2. Confidence-aware classification system
3. Real-time inference API design
4. Blockchain-based domain reputation system

**Suitable For:**
- Final year projects
- Research papers
- Cybersecurity demonstrations
- Academic presentations

---

## 🐛 Troubleshooting

### Model Not Found Error
```
❌ Failed to load models. Please train the model first.
```
**Solution:** Run `python train_model.py` first.

### Port Already in Use
```
❌ Address already in use: 5000
```
**Solution:** Change port in `app.py` or kill existing process:
```powershell
netstat -ano | findstr :5000
taskkill /PID <PID> /F
```

### Low Completeness Score
```
⚠️ Warning: Low feature completeness (45%)
```
**Solution:** This is expected for simple URLs. The system handles it with fallback values.

---

## 📚 References

- **Lexical Features**: Character-level analysis of URLs
- **Structural Features**: URL component analysis (domain, path, query)
- **Entropy Features**: Shannon entropy for randomness detection
- **Neural Networks**: Multi-layer perceptron for classification
- **Blockchain**: Distributed ledger for reputation management

---

## 👨‍💻 Development

**Author:** Academic Research Project  
**Version:** 1.0.0  
**Language:** Python 3.8+  
**Framework:** Flask, scikit-learn  
**License:** Academic Use  

---

## 🚦 Status Indicators

| Status | Meaning | Action |
|--------|---------|--------|
| 🟢 Safe | High confidence benign | Allow |
| 🟡 Suspicious | Low confidence or incomplete | Review |
| 🔴 Malicious | High confidence threat | Block |

---

## 📞 Support

For issues or questions:
1. Check logs: `logs/api.log`
2. Review predictions: `logs/predictions.jsonl`
3. Verify model files exist in `models/` directory

---

**🎉 You're ready to detect malicious domains in real-time!**
# maliciousDomainDetector
