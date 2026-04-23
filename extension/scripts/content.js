/**
 * Content Script - Injected into web pages to show warnings
 */

let currentResult = null;

/**
 * Listen for messages from background script
 */
chrome.runtime.onMessage.addListener((request, sender, sendResponse) => {
  if (request.action === 'urlChecked') {
    currentResult = request.result;
    
    // Show warning banner if malicious or suspicious
    if (request.result.status === 'malicious') {
      showWarningBanner(request.result, 'malicious');
    } else if (request.result.status === 'suspicious') {
      showWarningBanner(request.result, 'suspicious');
    }
  }
});

/**
 * Show warning banner at top of page
 */
function showWarningBanner(result, status) {
  // Remove existing banner if present
  const existing = document.getElementById('malicious-domain-warning');
  if (existing) {
    existing.remove();
  }

  // Create warning banner
  const banner = document.createElement('div');
  banner.id = 'malicious-domain-warning';
  banner.className = `mdd-warning-banner mdd-${status}`;
  
  const icon = status === 'malicious' ? '🛑' : '⚠️';
  const title = status === 'malicious' 
    ? 'MALICIOUS WEBSITE DETECTED!' 
    : 'SUSPICIOUS WEBSITE DETECTED!';
  
  const description = status === 'malicious'
    ? 'This website has been identified as potentially dangerous by our AI system. We strongly recommend leaving immediately.'
    : 'This website shows suspicious characteristics. Exercise caution and avoid entering sensitive information.';

  banner.innerHTML = `
    <div class="mdd-warning-content">
      <div class="mdd-warning-header">
        <span class="mdd-warning-icon">${icon}</span>
        <span class="mdd-warning-title">${title}</span>
        <button class="mdd-warning-close" id="mdd-close-warning">×</button>
      </div>
      <div class="mdd-warning-body">
        <p class="mdd-warning-description">${description}</p>
        <div class="mdd-warning-details">
          <div class="mdd-detail-item">
            <span class="mdd-detail-label">Classification:</span>
            <span class="mdd-detail-value">${result.prediction || 'Unknown'}</span>
          </div>
          <div class="mdd-detail-item">
            <span class="mdd-detail-label">Confidence:</span>
            <span class="mdd-detail-value">${(result.confidence * 100).toFixed(1)}%</span>
          </div>
          <div class="mdd-detail-item">
            <span class="mdd-detail-label">Feature Completeness:</span>
            <span class="mdd-detail-value">${(result.feature_completeness * 100).toFixed(1)}%</span>
          </div>
        </div>
        <div class="mdd-warning-actions">
          <button class="mdd-btn mdd-btn-danger" id="mdd-leave-site">Leave This Site</button>
          <button class="mdd-btn mdd-btn-secondary" id="mdd-proceed-anyway">Proceed Anyway (Not Recommended)</button>
        </div>
      </div>
    </div>
  `;

  // Insert at top of page
  document.body.insertBefore(banner, document.body.firstChild);

  // Add event listeners
  document.getElementById('mdd-close-warning').addEventListener('click', () => {
    banner.style.display = 'none';
  });

  document.getElementById('mdd-leave-site').addEventListener('click', () => {
    window.location.href = 'about:blank';
  });

  document.getElementById('mdd-proceed-anyway').addEventListener('click', () => {
    banner.style.display = 'none';
  });

  // Add page overlay for malicious sites
  if (status === 'malicious') {
    addPageOverlay();
  }
}

/**
 * Add semi-transparent overlay to discourage interaction
 */
function addPageOverlay() {
  const overlay = document.createElement('div');
  overlay.id = 'mdd-page-overlay';
  overlay.style.cssText = `
    position: fixed;
    top: 0;
    left: 0;
    width: 100%;
    height: 100%;
    background: rgba(220, 38, 38, 0.1);
    z-index: 999998;
    pointer-events: none;
  `;
  document.body.appendChild(overlay);
}

/**
 * Show floating indicator in corner
 */
function showFloatingIndicator(status) {
  const indicator = document.createElement('div');
  indicator.id = 'mdd-floating-indicator';
  indicator.className = `mdd-floating-indicator mdd-indicator-${status}`;
  
  const icons = {
    'safe': '✓',
    'suspicious': '?',
    'malicious': '!'
  };
  
  const colors = {
    'safe': '#10B981',
    'suspicious': '#F59E0B',
    'malicious': '#DC2626'
  };
  
  indicator.innerHTML = `
    <div style="
      background: ${colors[status]};
      color: white;
      padding: 8px 12px;
      border-radius: 20px;
      font-weight: bold;
      font-size: 14px;
      box-shadow: 0 2px 8px rgba(0,0,0,0.2);
    ">
      ${icons[status]} ${status.toUpperCase()}
    </div>
  `;
  
  indicator.style.cssText = `
    position: fixed;
    bottom: 20px;
    right: 20px;
    z-index: 999999;
    cursor: pointer;
  `;
  
  indicator.addEventListener('click', () => {
    if (currentResult) {
      showWarningBanner(currentResult, status);
    }
  });
  
  document.body.appendChild(indicator);
  
  // Auto-hide after 5 seconds for safe sites
  if (status === 'safe') {
    setTimeout(() => {
      indicator.style.opacity = '0';
      indicator.style.transition = 'opacity 0.5s';
      setTimeout(() => indicator.remove(), 500);
    }, 5000);
  }
}

console.log('🛡️ Malicious Domain Detector content script loaded');
