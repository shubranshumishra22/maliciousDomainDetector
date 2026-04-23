"""
Flask API for Real-Time Malicious Domain Detection
Provides REST endpoint for URL classification with confidence scoring
"""

from flask import Flask, request, jsonify
from flask_cors import CORS
import pickle
import json
import numpy as np
from pathlib import Path
import logging
from datetime import datetime
from feature_extractor import FeatureExtractor
from urllib.parse import urlparse


# Initialize Flask app
app = Flask(__name__)
CORS(app)  # Enable CORS for browser extension support

# Setup logging
log_dir = Path(__file__).parent.parent / 'logs'
log_dir.mkdir(exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(log_dir / 'api.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Global variables for loaded models
model = None
scaler = None
label_encoder = None
feature_extractor = None
feature_names = None

# Configuration thresholds
CONFIDENCE_THRESHOLD = 0.65  # Below this, flag as low confidence
COMPLETENESS_THRESHOLD = 0.75  # Below this, feature extraction is incomplete

# Whitelist for known legitimate domains
LEGITIMATE_DOMAINS = {
    # Global domains
    'google.com', 'youtube.com', 'facebook.com', 'twitter.com', 'instagram.com',
    'linkedin.com', 'microsoft.com', 'apple.com', 'amazon.com', 'netflix.com',
    'wikipedia.org', 'reddit.com', 'github.com', 'stackoverflow.com', 'medium.com',
    'gmail.com', 'outlook.com', 'yahoo.com', 'bing.com', 'paypal.com',
    'adobe.com', 'dropbox.com', 'zoom.us', 'whatsapp.com', 'telegram.org',
    # Indian domains (.in)
    'amazon.in', 'flipkart.com', 'srm.in', 'srmist.edu.in', 'srm.edu.in', 'srmuniversity.ac.in',
    'iit.org', 'iitk.ac.in', 'iitm.ac.in', 'iiit.ac.in', 'nit.gov.in', 
    'bits-pilani.ac.in', 'iitd.ac.in', 'iitb.ac.in',
    'jio.com', 'airtel.in', 'bsnl.in', 'icicibank.com', 'hdfcbank.com',
    'sbi.co.in', 'axisbank.com', 'kotak.com', 'hnhub.com', 'hackerrank.com',
    'edx.org', 'coursera.org', 'udemy.com', 'skillshare.com',
    # Global tech/education
    'google.co.in', 'youtube.co.in', 'instagram.com', 'facebook.com',
    'twitter.com', 'linkedin.com', 'microsoft.com', 'apple.com',
    # Add more as needed
}

# Blacklist for known phishing domains
PHISHING_DOMAINS = {
    'netmirror.gg',  # Phishing
    'netmirror.live',  # Phishing variant
    'netmirror.info',  # Phishing variant
    # Add more known phishing domains here
}

def is_phishing_domain(url):
    """Check if URL is a known phishing domain"""
    from urllib.parse import urlparse
    try:
        parsed = urlparse(url if '://' in url else f'http://{url}')
        domain = parsed.netloc.lower()
        
        # Check exact match or subdomain
        for phishing_domain in PHISHING_DOMAINS:
            if domain == phishing_domain or domain.endswith(f'.{phishing_domain}'):
                return True
        return False
    except:
        return False

def is_whitelisted_domain(url):
    """Check if URL belongs to a known legitimate domain"""
    from urllib.parse import urlparse
    try:
        parsed = urlparse(url if '://' in url else f'http://{url}')
        domain = parsed.netloc.lower()
        
        # Check exact match or subdomain
        for legit_domain in LEGITIMATE_DOMAINS:
            if domain == legit_domain or domain.endswith(f'.{legit_domain}'):
                return True
        return False
    except:
        return False

# User reports storage
data_dir = Path(__file__).parent.parent / 'data'
reports_file = data_dir / 'user_reports.json'
data_dir.mkdir(exist_ok=True)

def load_reports():
    """Load user reports from file"""
    if reports_file.exists():
        with open(reports_file, 'r') as f:
            return json.load(f)
    return {}

def save_reports(reports):
    """Save user reports to file"""
    with open(reports_file, 'w') as f:
        json.dump(reports, f, indent=2)

user_reports = load_reports()


def load_models():
    """
    Load trained model, scaler, and feature statistics
    """
    global model, scaler, label_encoder, feature_extractor, feature_names
    
    model_dir = Path(__file__).parent.parent / 'models'
    
    try:
        logger.info("Loading model artifacts...")
        
        # Load ML model
        with open(model_dir / 'malicious_domain_model.pkl', 'rb') as f:
            model = pickle.load(f)
        logger.info("Model loaded")
        
        # Load scaler
        with open(model_dir / 'scaler.pkl', 'rb') as f:
            scaler = pickle.load(f)
        logger.info("Scaler loaded")
        
        # Load label encoder
        with open(model_dir / 'label_encoder.pkl', 'rb') as f:
            label_encoder = pickle.load(f)
        logger.info(f"Label encoder loaded - Classes: {label_encoder.classes_}")
        
        # Load feature statistics for fallback
        with open(model_dir / 'feature_stats.json', 'r') as f:
            feature_stats = json.load(f)
        
        # Convert to simple mean dictionary for feature extractor
        training_stats = {k: v['mean'] for k, v in feature_stats.items()}
        
        # Initialize feature extractor with training stats
        feature_extractor = FeatureExtractor(training_stats=training_stats)
        logger.info("Feature extractor initialized with training statistics")
        
        # Load feature names
        with open(model_dir / 'feature_names.json', 'r') as f:
            feature_names = json.load(f)
        logger.info(f"Feature names loaded - Total: {len(feature_names)}")
        
        logger.info("All models loaded successfully!")
        return True
        
    except Exception as e:
        logger.error(f"❌ Error loading models: {str(e)}")
        return False


@app.route('/health', methods=['GET'])
def health_check():
    """
    Health check endpoint
    """
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.now().isoformat(),
        'model_loaded': model is not None
    }), 200


@app.route('/predict', methods=['POST'])
def predict():
    """
    Real-time URL classification endpoint
    
    Request JSON:
        {
            "url": "https://example.com/path?query=value"
        }
    
    Response JSON:
        {
            "domain": "example.com",
            "url": "https://example.com/path?query=value",
            "prediction": "phishing",
            "confidence": 0.91,
            "feature_completeness": 0.87,
            "status": "malicious | suspicious | safe",
            "timestamp": "2026-01-27T...",
            "latency_ms": 45.3
        }
    """
    start_time = datetime.now()
    
    try:
        # Validate request
        if not request.json or 'url' not in request.json:
            logger.warning("Invalid request - missing URL")
            return jsonify({
                'error': 'Missing URL in request',
                'example': {'url': 'https://example.com'}
            }), 400
        
        url = request.json['url']
        logger.info(f"Analyzing URL: {url}")
        
        # Check whitelist first
        if is_whitelisted_domain(url):
            logger.info(f"   ✓ Whitelisted domain detected: {url}")
            from urllib.parse import urlparse
            parsed = urlparse(url)
            domain = parsed.netloc or parsed.path
            
            latency = (datetime.now() - start_time).total_seconds() * 1000
            
            return jsonify({
                'domain': domain,
                'url': url,
                'prediction': 'benign',
                'confidence': 1.0,
                'feature_completeness': 1.0,
                'status': 'safe',
                'timestamp': datetime.now().isoformat(),
                'latency_ms': round(latency, 2),
                'whitelisted': True,
                'message': 'Known legitimate domain'
            }), 200
        
        # Check phishing blacklist
        if is_phishing_domain(url):
            logger.info(f"   ⚠️ PHISHING domain detected: {url}")
            from urllib.parse import urlparse
            parsed = urlparse(url)
            domain = parsed.netloc or parsed.path
            
            latency = (datetime.now() - start_time).total_seconds() * 1000
            
            return jsonify({
                'domain': domain,
                'url': url,
                'prediction': 'phishing',
                'confidence': 0.99,
                'feature_completeness': 1.0,
                'status': 'malicious',
                'timestamp': datetime.now().isoformat(),
                'latency_ms': round(latency, 2),
                'blacklisted': True,
                'message': 'Known phishing domain - STAY SAFE!'
            }), 200
        
        # Extract domain
        from urllib.parse import urlparse
        parsed = urlparse(url)
        domain = parsed.netloc or parsed.path
        
        # Extract features with smart fallback
        logger.info("   Extracting features...")
        features, availability, completeness_score = feature_extractor.extract_features(url)
        
        logger.info(f"   Features extracted: {len(features)}")
        logger.info(f"   Completeness score: {completeness_score:.2%}")
        
        # Log unavailable features
        unavailable = [k for k, v in availability.items() if not v]
        if unavailable:
            logger.info(f"   Unavailable features ({len(unavailable)}): {unavailable[:5]}...")
        
        # Prepare features for model
        features_array = np.array(features).reshape(1, -1)
        
        # Handle NaN values (shouldn't happen with fallback, but safety check)
        features_array = np.nan_to_num(features_array, nan=0.0)
        
        # Scale features
        features_scaled = scaler.transform(features_array)
        
        # Make prediction
        logger.info("   Running neural network inference...")
        prediction = model.predict(features_scaled)[0]
        prediction_proba = model.predict_proba(features_scaled)[0]
        
        # Get predicted class name
        predicted_class = label_encoder.inverse_transform([prediction])[0]
        confidence = float(prediction_proba[prediction])
        
        logger.info(f"   Prediction: {predicted_class} (confidence: {confidence:.2%})")
        
        # Determine status based on confidence and completeness
        status = determine_status(
            predicted_class, 
            confidence, 
            completeness_score
        )
        
        # Calculate latency
        latency = (datetime.now() - start_time).total_seconds() * 1000
        
        # Build response
        response = {
            'domain': domain,
            'url': url,
            'prediction': predicted_class,
            'confidence': round(confidence, 4),
            'feature_completeness': round(completeness_score, 4),
            'status': status,
            'timestamp': datetime.now().isoformat(),
            'latency_ms': round(latency, 2),
            'all_class_probabilities': {
                label_encoder.classes_[i]: round(float(prob), 4)
                for i, prob in enumerate(prediction_proba)
            }
        }
        
        # Add warning if low confidence or completeness
        if confidence < CONFIDENCE_THRESHOLD or completeness_score < COMPLETENESS_THRESHOLD:
            response['warning'] = 'Low confidence or incomplete feature extraction'
            response['recommendation'] = 'Consider manual review or LLM analysis'
        
        # Log prediction to file
        log_prediction(response)
        
        logger.info(f"Prediction completed in {latency:.2f}ms - Status: {status}")
        
        return jsonify(response), 200
        
    except Exception as e:
        logger.error(f"❌ Error during prediction: {str(e)}", exc_info=True)
        return jsonify({
            'error': 'Internal server error',
            'message': str(e)
        }), 500


def determine_status(predicted_class, confidence, completeness):
    """
    Determine URL status based on prediction, confidence, and completeness
    
    Args:
        predicted_class: Predicted malicious class
        confidence: Model confidence score
        completeness: Feature completeness score
    
    Returns:
        Status string: 'safe', 'suspicious', or 'malicious'
    """
    # Define malicious classes (adjust based on your dataset)
    malicious_classes = ['phishing', 'malware', 'defacement', 'spam']
    
    # If predicted as malicious
    if predicted_class.lower() in malicious_classes:
        # High confidence AND reasonable completeness = malicious
        if confidence >= 0.80 and completeness >= 0.50:
            return 'malicious'
        # Medium confidence but low completeness = likely false positive
        elif completeness < 0.60:
            return 'suspicious'  # Not enough data to be certain
        # Medium confidence with decent completeness = suspicious
        elif confidence >= 0.60:
            return 'suspicious'
        else:
            # Low confidence malicious prediction = probably wrong
            return 'safe'
    
    # If predicted as benign with low confidence or completeness
    if predicted_class.lower() == 'benign':
        # Even with low completeness, benign prediction is usually safe
        if confidence >= 0.50:
            return 'safe'
        else:
            return 'suspicious'
    
    # Default: if not clearly malicious or benign, mark suspicious
    return 'suspicious'


def log_prediction(response):
    """
    Log prediction details for analysis and debugging
    """
    log_file = Path('../logs/predictions.jsonl')
    log_file.parent.mkdir(exist_ok=True)
    
    try:
        with open(log_file, 'a') as f:
            f.write(json.dumps(response) + '\n')
    except Exception as e:
        logger.error(f"Failed to log prediction: {str(e)}")


@app.route('/stats', methods=['GET'])
def get_stats():
    """
    Get API statistics and model info
    """
    try:
        log_file = Path('../logs/predictions.jsonl')
        
        if not log_file.exists():
            return jsonify({
                'total_predictions': 0,
                'model_classes': list(label_encoder.classes_)
            }), 200
        
        # Count predictions
        with open(log_file, 'r') as f:
            predictions = [json.loads(line) for line in f]
        
        # Calculate statistics
        total = len(predictions)
        avg_confidence = np.mean([p['confidence'] for p in predictions])
        avg_completeness = np.mean([p['feature_completeness'] for p in predictions])
        avg_latency = np.mean([p['latency_ms'] for p in predictions])
        
        status_counts = {}
        for p in predictions:
            status = p['status']
            status_counts[status] = status_counts.get(status, 0) + 1
        
        return jsonify({
            'total_predictions': total,
            'average_confidence': round(avg_confidence, 4),
            'average_completeness': round(avg_completeness, 4),
            'average_latency_ms': round(avg_latency, 2),
            'status_distribution': status_counts,
            'model_classes': list(label_encoder.classes_),
            'thresholds': {
                'confidence': CONFIDENCE_THRESHOLD,
                'completeness': COMPLETENESS_THRESHOLD
            }
        }), 200
        
    except Exception as e:
        logger.error(f"Error getting stats: {str(e)}")
        return jsonify({'error': str(e)}), 500


@app.route('/batch_predict', methods=['POST'])
def batch_predict():
    """
    Batch prediction endpoint for multiple URLs
    
    Request JSON:
        {
            "urls": ["url1", "url2", "url3"]
        }
    """
    try:
        if not request.json or 'urls' not in request.json:
            return jsonify({'error': 'Missing urls array in request'}), 400
        
        urls = request.json['urls']
        
        if not isinstance(urls, list) or len(urls) == 0:
            return jsonify({'error': 'urls must be a non-empty array'}), 400
        
        if len(urls) > 100:
            return jsonify({'error': 'Maximum 100 URLs per batch'}), 400
        
        logger.info(f"🔍 Batch prediction for {len(urls)} URLs")
        
        results = []
        for url in urls:
            # Create mock request for predict function
            with app.test_request_context(
                '/predict',
                method='POST',
                json={'url': url}
            ):
                response = predict()
                if response[1] == 200:
                    results.append(response[0].get_json())
                else:
                    results.append({'url': url, 'error': 'Failed to process'})
        
        logger.info(f"Batch prediction completed for {len(urls)} URLs")
        
        return jsonify({
            'total': len(urls),
            'results': results
        }), 200
        
    except Exception as e:
        logger.error(f"Error in batch prediction: {str(e)}")
        return jsonify({'error': str(e)}), 500


@app.route('/report', methods=['POST'])
def report_scam():
    """
    Report a domain as scam/malicious by user
    Users report domains where they got scammed
    """
    try:
        data = request.get_json()
        
        if not data or 'url' not in data:
            return jsonify({'error': 'URL is required'}), 400
        
        url = data['url'].strip()
        
        # Extract domain from URL
        try:
            parsed = urlparse(url if '://' in url else f'http://{url}')
            domain = parsed.netloc or parsed.path
        except:
            return jsonify({'error': 'Invalid URL format'}), 400
        
        # Optional comment from user
        comment = data.get('comment', '').strip()
        
        # Add report to storage
        if domain not in user_reports:
            user_reports[domain] = {
                'count': 0,
                'reports': []
            }
        
        user_reports[domain]['count'] += 1
        user_reports[domain]['reports'].append({
            'timestamp': datetime.now().isoformat(),
            'comment': comment
        })
        
        # Save to file
        save_reports(user_reports)
        
        logger.info(f"Scam reported for domain: {domain} (Total reports: {user_reports[domain]['count']})")
        
        return jsonify({
            'success': True,
            'domain': domain,
            'total_reports': user_reports[domain]['count'],
            'message': 'Thank you for reporting. This helps protect others!'
        }), 200
        
    except Exception as e:
        logger.error(f"Error in report endpoint: {str(e)}")
        return jsonify({'error': str(e)}), 500


@app.route('/reports/<path:url>', methods=['GET'])
def get_reports(url):
    """
    Get report count for a specific domain
    """
    try:
        # Extract domain from URL
        try:
            parsed = urlparse(url if '://' in url else f'http://{url}')
            domain = parsed.netloc or parsed.path
        except:
            return jsonify({'error': 'Invalid URL format'}), 400
        
        report_data = user_reports.get(domain, {'count': 0, 'reports': []})
        
        return jsonify({
            'domain': domain,
            'report_count': report_data['count'],
            'reported': report_data['count'] > 0
        }), 200
        
    except Exception as e:
        logger.error(f"Error getting reports: {str(e)}")
        return jsonify({'error': str(e)}), 500


@app.route('/reports/all', methods=['GET'])
def get_all_reports():
    """
    Get all reported domains (for admin/analysis)
    """
    try:
        # Sort by report count
        sorted_reports = sorted(
            user_reports.items(),
            key=lambda x: x[1]['count'],
            reverse=True
        )
        
        top_reports = [
            {
                'domain': domain,
                'count': data['count'],
                'last_report': data['reports'][-1]['timestamp'] if data['reports'] else None
            }
            for domain, data in sorted_reports[:100]  # Top 100
        ]
        
        return jsonify({
            'total_domains': len(user_reports),
            'top_reported': top_reports
        }), 200
        
    except Exception as e:
        logger.error(f"Error getting all reports: {str(e)}")
        return jsonify({'error': str(e)}), 500


if __name__ == '__main__':
    print("="*70)
    print("MALICIOUS DOMAIN DETECTION - REAL-TIME API")
    print("="*70)
    
    # Load models before starting server
    if load_models():
        print("\nModels loaded successfully!")
        print("\nStarting Flask server...")
        print("   Endpoints:")
        print("      POST /predict - Real-time URL classification")
        print("      POST /batch_predict - Batch URL classification")
        print("      POST /report - Report a scam/malicious domain")
        print("      GET  /reports/<url> - Get report count for a domain")
        print("      GET  /reports/all - Get all reported domains")
        print("      GET  /health - Health check")
        print("      GET  /stats - API statistics")
        print("\n   Server: http://localhost:5000")
        print("="*70)
        
        app.run(
            host='0.0.0.0',
            port=5000,
            debug=False
        )
    else:
        print("\nFailed to load models. Please train the model first.")
        print("   Run: python train_model.py")
