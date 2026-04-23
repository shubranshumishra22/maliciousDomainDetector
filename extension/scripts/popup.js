/**
 * Popup Script - Handles extension popup UI
 */

const API_BASE_URL = 'http://localhost:5000';
const THREAT_API_URL = 'http://localhost:5001';
const BLOCKCHAIN_API_URL = 'http://localhost:3000';
let currentUrl = '';

// Load current tab status on popup open
document.addEventListener('DOMContentLoaded', async () => {
  console.log('🎨 Popup loaded');
  
  // Load statistics
  loadStatistics();
  
  // Load current tab status
  loadCurrentTabStatus();
  
  // Check API connection
  checkAPIConnection();
  
  // Setup event listeners
  setupEventListeners();
});

/**
 * Load current tab status
 */
async function loadCurrentTabStatus() {
  const statusElement = document.getElementById('current-url-status');
  
  try {
    chrome.runtime.sendMessage({ action: 'getCurrentTab' }, (response) => {
      if (response.error) {
        statusElement.innerHTML = `
          <span class="error-text">❌ ${response.error}</span>
        `;
        return;
      }
      
      displayURLStatus(response.url, response.result);
    });
  } catch (error) {
    console.error('Error loading current tab:', error);
    statusElement.innerHTML = `
      <span class="error-text">❌ Error loading page status</span>
    `;
  }
}

/**
 * Display URL status
 */
function displayURLStatus(url, result) {
  const statusElement = document.getElementById('current-url-status');
  const statusCard = document.getElementById('status-card');
  
  // Store current URL globally
  currentUrl = url;
  
  // Load report count for this URL
  loadReportCount(url);
  
  // Hide loading
  statusElement.style.display = 'none';
  statusCard.style.display = 'block';
  
  // Determine status styling
  let statusClass, statusIcon, statusTextContent;
  
  if (result.error) {
    statusClass = 'status-error';
    statusIcon = '❌';
    statusTextContent = 'Error Checking URL';
  } else {
    switch (result.status) {
      case 'safe':
        statusClass = 'status-safe';
        statusIcon = '✅';
        statusTextContent = 'Safe Website';
        break;
      case 'suspicious':
        statusClass = 'status-suspicious';
        statusIcon = '⚠️';
        statusTextContent = 'Suspicious Website';
        break;
      case 'malicious':
        statusClass = 'status-malicious';
        statusIcon = '🛑';
        statusTextContent = 'Malicious Website';
        break;
      default:
        statusClass = 'status-unknown';
        statusIcon = '❓';
        statusTextContent = 'Unknown Status';
    }
  }
  
  // Update status card
  statusCard.className = `status-card ${statusClass}`;
  document.getElementById('status-icon').textContent = statusIcon;
  document.getElementById('status-text').textContent = statusTextContent;
  
  // Update details
  const domain = new URL(url).hostname;
  document.getElementById('domain-value').textContent = domain;
  document.getElementById('classification-value').textContent = result.prediction || 'N/A';
  document.getElementById('confidence-value').textContent = 
    result.confidence ? `${(result.confidence * 100).toFixed(1)}%` : 'N/A';
  document.getElementById('completeness-value').textContent = 
    result.feature_completeness ? `${(result.feature_completeness * 100).toFixed(1)}%` : 'N/A';
  document.getElementById('latency-value').textContent = 
    result.latency_ms ? `${result.latency_ms.toFixed(1)}ms` : 'N/A';

  // ── Trigger new panels (non-blocking) ──
  try {
    const hostname = new URL(url).hostname;
    loadAIExplanation(hostname);
    loadOnChainRecord(hostname);
  } catch (_) { /* ignore parse errors for non-http URLs */ }
}

/**
 * Load AI Explanation from Threat Detection API (POST /check)
 */
async function loadAIExplanation(domain) {
  const loadingEl = document.getElementById('ai-loading');
  const resultEl  = document.getElementById('ai-result');
  const errorEl   = document.getElementById('ai-error');
  loadingEl.style.display = 'block';
  resultEl.style.display  = 'none';
  errorEl.style.display   = 'none';

  try {
    const resp = await fetch(`${THREAT_API_URL}/check`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ domain }),
    });
    if (!resp.ok) throw new Error('API error');
    const data = await resp.json();
    const ta = data.threat_analysis || {};

    // Status badge
    const badge = document.getElementById('ai-status-badge');
    badge.textContent = ta.status || '—';
    badge.className = 'ai-badge ai-badge-' + (ta.status || 'safe').toLowerCase();

    document.getElementById('ai-confidence').textContent = ta.confidence ? `Confidence: ${ta.confidence}` : '';
    document.getElementById('ai-model-tag').textContent = ta.ai_model || '';
    document.getElementById('ai-reason').textContent = ta.reason || '';

    const ul = document.getElementById('ai-indicators');
    ul.innerHTML = '';
    (ta.indicators || []).forEach(ind => {
      const li = document.createElement('li');
      li.textContent = ind;
      ul.appendChild(li);
    });

    loadingEl.style.display = 'none';
    resultEl.style.display  = 'block';
  } catch (e) {
    console.error('AI explanation error:', e);
    loadingEl.style.display = 'none';
    errorEl.style.display   = 'block';
  }
}

/**
 * Load On-chain Record from Blockchain Resolver API
 */
async function loadOnChainRecord(domain) {
  const loadingEl = document.getElementById('chain-loading');
  const resultEl  = document.getElementById('chain-result');
  const errorEl   = document.getElementById('chain-error');
  loadingEl.style.display = 'block';
  resultEl.style.display  = 'none';
  errorEl.style.display   = 'none';

  try {
    const resp = await fetch(`${BLOCKCHAIN_API_URL}/resolve/${encodeURIComponent(domain)}`, { method: 'GET' });
    if (!resp.ok) throw new Error('API error');
    const data = await resp.json();

    document.getElementById('chain-exists').textContent = data.exists ? '✅ Yes' : '❌ No';
    document.getElementById('chain-owner').textContent  = data.exists ? (data.owner || '—') : '—';
    document.getElementById('chain-ip').textContent     = data.exists ? (data.ip || '—') : '—';
    document.getElementById('chain-ttl').textContent    = data.exists ? `${data.ttl}s` : '—';
    document.getElementById('chain-registered').textContent = data.exists && data.registeredAt
      ? new Date(data.registeredAt * 1000).toLocaleString()
      : '—';

    loadingEl.style.display = 'none';
    resultEl.style.display  = 'block';
  } catch (e) {
    console.error('Blockchain lookup error:', e);
    loadingEl.style.display = 'none';
    errorEl.style.display   = 'block';
  }
}

/**
 * Load statistics
 */
function loadStatistics() {
  chrome.runtime.sendMessage({ action: 'getStats' }, (response) => {
    if (response && response.stats) {
      const stats = response.stats;
      document.getElementById('stat-safe').textContent = stats.safe || 0;
      document.getElementById('stat-suspicious').textContent = stats.suspicious || 0;
      document.getElementById('stat-blocked').textContent = stats.blocked || 0;
      document.getElementById('stat-total').textContent = stats.totalChecked || 0;
    }
  });
}

/**
 * Check API connection
 */
async function checkAPIConnection() {
  const statusElement = document.getElementById('api-status');
  
  try {
    const response = await fetch('http://localhost:5000/health');
    if (response.ok) {
      statusElement.innerHTML = '<span class="status-dot status-dot-online"></span> API Connected';
      statusElement.classList.add('api-online');
    } else {
      throw new Error('API not responding');
    }
  } catch (error) {
    statusElement.innerHTML = '<span class="status-dot status-dot-offline"></span> API Offline';
    statusElement.classList.add('api-offline');
  }
}

/**
 * Setup event listeners
 */
function setupEventListeners() {
  // Check now button
  document.getElementById('check-now-btn').addEventListener('click', () => {
    document.getElementById('current-url-status').style.display = 'flex';
    document.getElementById('status-card').style.display = 'none';
    loadCurrentTabStatus();
  });
  
  // Clear cache button
  document.getElementById('clear-cache-btn').addEventListener('click', () => {
    const btn = document.getElementById('clear-cache-btn');
    const originalText = btn.innerHTML;
    btn.disabled = true;
    btn.innerHTML = '<span>⏳</span> Clearing...';
    
    // Clear both cache and statistics
    chrome.runtime.sendMessage({ action: 'clearCache' }, (response) => {
      if (response && response.success) {
        // Also clear statistics
        chrome.runtime.sendMessage({ action: 'clearStats' }, (statsResponse) => {
          btn.disabled = false;
          btn.innerHTML = originalText;
          
          if (statsResponse && statsResponse.success) {
            showNotification('✓ Cache and statistics cleared!', 'success');
            // Reload statistics display
            loadStatistics();
          } else {
            showNotification('✓ Cache cleared (stats may persist)', 'success');
          }
        });
      } else {
        btn.disabled = false;
        btn.innerHTML = originalText;
        showNotification('✗ Failed to clear cache', 'error');
      }
    });
  });
  
  // Settings link
  document.getElementById('settings-link').addEventListener('click', (e) => {
    e.preventDefault();
    // TODO: Open settings page
    showNotification('Settings coming soon!', 'info');
  });
  
  // About link
  document.getElementById('about-link').addEventListener('click', (e) => {
    e.preventDefault();
    showAboutModal();
  });
  
  // Report button
  document.getElementById('report-btn').addEventListener('click', () => {
    document.getElementById('report-form').classList.remove('hidden');
    document.getElementById('report-btn').style.display = 'none';
  });
  
  // Cancel report
  document.getElementById('cancel-report').addEventListener('click', () => {
    document.getElementById('report-form').classList.add('hidden');
    document.getElementById('report-btn').style.display = 'flex';
    document.getElementById('report-comment').value = '';
  });
  
  // Submit report
  document.getElementById('submit-report').addEventListener('click', async () => {
    const comment = document.getElementById('report-comment').value.trim();
    await submitReport(currentUrl, comment);
  });
}

/**
 * Load report count for current URL
 */
async function loadReportCount(url) {
  const reportCountElement = document.getElementById('report-count');
  const reportLabelElement = document.querySelector('.report-label');
  
  try {
    const response = await fetch(`${API_BASE_URL}/reports/${encodeURIComponent(url)}`);
    const data = await response.json();
    
    const count = data.report_count || 0;
    reportCountElement.textContent = count;
    
    // Update label for grammar
    if (count === 1) {
      reportLabelElement.textContent = 'person reported this site as scam';
    } else {
      reportLabelElement.textContent = 'people reported this site as scam';
    }
    
    // Update card styling based on count
    const reportsCard = document.getElementById('reports-info');
    if (count > 0) {
      reportsCard.style.background = '#FEE2E2';
      reportsCard.style.borderColor = '#DC2626';
      reportCountElement.style.color = '#DC2626';
    } else {
      reportsCard.style.background = '#FEF3C7';
      reportsCard.style.borderColor = '#F59E0B';
      reportCountElement.style.color = '#D97706';
    }
    
  } catch (error) {
    console.error('Error loading report count:', error);
    reportCountElement.textContent = '-';
  }
}

/**
 * Submit scam report
 */
async function submitReport(url, comment) {
  const submitBtn = document.getElementById('submit-report');
  const originalText = submitBtn.textContent;
  
  try {
    submitBtn.disabled = true;
    submitBtn.textContent = 'Submitting...';
    
    const response = await fetch(`${API_BASE_URL}/report`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json'
      },
      body: JSON.stringify({
        url: url,
        comment: comment
      })
    });
    
    const data = await response.json();
    
    if (response.ok && data.success) {
      // Hide form
      document.getElementById('report-form').classList.add('hidden');
      document.getElementById('report-btn').style.display = 'none';
      
      // Show success message
      const successMsg = document.getElementById('report-success');
      successMsg.classList.remove('hidden');
      
      // Update report count
      await loadReportCount(url);
      
      // Clear form
      document.getElementById('report-comment').value = '';
      
      // Hide success message after 5 seconds
      setTimeout(() => {
        successMsg.classList.add('hidden');
        document.getElementById('report-btn').style.display = 'flex';
      }, 5000);
      
    } else {
      showNotification('Failed to submit report. Please try again.', 'error');
      document.getElementById('report-form').classList.remove('hidden');
      document.getElementById('report-btn').style.display = 'none';
    }
    
  } catch (error) {
    console.error('Error submitting report:', error);
    showNotification('Error submitting report. Check API connection.', 'error');
  } finally {
    submitBtn.disabled = false;
    submitBtn.textContent = originalText;
  }
}

/**
 * Show notification
 */
function showNotification(message, type = 'info') {
  // Create notification element
  const notification = document.createElement('div');
  notification.className = `notification notification-${type}`;
  notification.textContent = message;
  
  // Color based on type
  let bgColor = '#3B82F6'; // info - blue
  if (type === 'success') bgColor = '#10B981'; // green
  if (type === 'error') bgColor = '#DC2626'; // red
  
  notification.style.cssText = `
    position: fixed;
    top: 10px;
    left: 50%;
    transform: translateX(-50%);
    padding: 10px 20px;
    border-radius: 6px;
    background: ${bgColor};
    color: white;
    font-size: 12px;
    z-index: 10000;
    animation: slideDown 0.3s ease;
  `;
  
  document.body.appendChild(notification);
  
  setTimeout(() => {
    notification.style.opacity = '0';
    notification.style.transition = 'opacity 0.3s';
    setTimeout(() => notification.remove(), 300);
  }, 3000);
}

/**
 * Show about modal
 */
function showAboutModal() {
  const modal = document.createElement('div');
  modal.className = 'modal';
  modal.innerHTML = `
    <div class="modal-content">
      <div class="modal-header">
        <h2>About Malicious Domain Detector</h2>
        <button class="modal-close">×</button>
      </div>
      <div class="modal-body">
        <p><strong>Version:</strong> 1.0.0</p>
        <p><strong>Technology:</strong> AI + ML + LLM + Blockchain</p>
        <p><strong>Model Accuracy:</strong> 96.70%</p>
        <p><strong>Features:</strong> 80+ URL analysis points</p>
        <br>
        <p>This extension uses machine learning to detect malicious websites in real-time, protecting you from phishing, malware, and other online threats.</p>
        <br>
        <p><strong>API:</strong> <a href="http://localhost:5000" target="_blank">http://localhost:5000</a></p>
      </div>
    </div>
  `;
  
  document.body.appendChild(modal);
  
  modal.querySelector('.modal-close').addEventListener('click', () => {
    modal.remove();
  });
  
  modal.addEventListener('click', (e) => {
    if (e.target === modal) {
      modal.remove();
    }
  });
}

// ═══════════════════════════════════════════════════════════════
//   BLOCKCHAIN MANAGER — Search / Register / Update / Revoke
// ═══════════════════════════════════════════════════════════════

/* Tab switching */
document.querySelectorAll('.bc-tab').forEach(tab => {
  tab.addEventListener('click', () => {
    document.querySelectorAll('.bc-tab').forEach(t => t.classList.remove('active'));
    document.querySelectorAll('.bc-tab-content').forEach(c => c.classList.remove('active'));
    tab.classList.add('active');
    document.getElementById(tab.dataset.tab).classList.add('active');
  });
});

/* Helper: show result inside a container */
function _bcShowResult(containerId, html, isError = false) {
  const el = document.getElementById(containerId);
  el.innerHTML = html;
  el.className = isError ? 'bc-result bc-result-error' : 'bc-result bc-result-ok';
  el.style.display = 'block';
}

/* Search */
document.getElementById('bc-search-btn')?.addEventListener('click', async () => {
  const domain = document.getElementById('bc-search-domain').value.trim();
  if (!domain) return _bcShowResult('bc-search-result', 'Please enter a domain name.', true);
  const btn = document.getElementById('bc-search-btn');
  btn.disabled = true; btn.textContent = 'Searching…';
  try {
    const resp = await fetch(`${BLOCKCHAIN_API_URL}/resolve/${encodeURIComponent(domain)}`);
    const data = await resp.json();
    if (!resp.ok) throw new Error(data.error || 'Lookup failed');
    if (!data.exists) {
      _bcShowResult('bc-search-result', `<b>${domain}</b> is <span class="bc-tag bc-tag-no">NOT registered</span> on-chain.`);
    } else {
      _bcShowResult('bc-search-result', `
        <div class="bc-record">
          <div class="bc-rec-row"><span>Domain</span><b>${data.domain}</b></div>
          <div class="bc-rec-row"><span>Owner</span><code>${data.owner}</code></div>
          <div class="bc-rec-row"><span>IP</span><b>${data.ip}</b></div>
          <div class="bc-rec-row"><span>TTL</span>${data.ttl}s</div>
          <div class="bc-rec-row"><span>Registered</span>${new Date(data.registeredAt * 1000).toLocaleString()}</div>
        </div>`);
    }
  } catch (e) {
    _bcShowResult('bc-search-result', `❌ ${e.message}`, true);
  } finally { btn.disabled = false; btn.textContent = 'Search On-chain'; }
});

/* Register */
document.getElementById('bc-register-btn')?.addEventListener('click', async () => {
  const domain = document.getElementById('bc-reg-domain').value.trim();
  const ip = document.getElementById('bc-reg-ip').value.trim();
  const ttl = parseInt(document.getElementById('bc-reg-ttl').value) || 3600;
  if (!domain || !ip) return _bcShowResult('bc-register-result', 'Domain and IP are required.', true);
  const btn = document.getElementById('bc-register-btn');
  btn.disabled = true; btn.textContent = 'Registering…';
  try {
    const resp = await fetch(`${BLOCKCHAIN_API_URL}/register`, {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ domain, ip, ttl }),
    });
    const data = await resp.json();
    if (!resp.ok) throw new Error(data.error || 'Registration failed');
    _bcShowResult('bc-register-result', `✅ <b>${data.domain}</b> registered!<br>TX: <code>${data.txHash.slice(0,18)}…</code>`);
    // Refresh the On-chain Record panel if this domain matches current page
    try { const h = new URL(currentUrl).hostname; if (h === data.domain) loadOnChainRecord(h); } catch(_) {}
  } catch (e) {
    _bcShowResult('bc-register-result', `❌ ${e.message}`, true);
  } finally { btn.disabled = false; btn.textContent = 'Register Domain'; }
});

/* Update */
document.getElementById('bc-update-btn')?.addEventListener('click', async () => {
  const domain = document.getElementById('bc-upd-domain').value.trim();
  const ip = document.getElementById('bc-upd-ip').value.trim();
  const ttl = parseInt(document.getElementById('bc-upd-ttl').value) || 3600;
  if (!domain || !ip) return _bcShowResult('bc-update-result', 'Domain and new IP are required.', true);
  const btn = document.getElementById('bc-update-btn');
  btn.disabled = true; btn.textContent = 'Updating…';
  try {
    const resp = await fetch(`${BLOCKCHAIN_API_URL}/update`, {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ domain, newIp: ip, newTtl: ttl }),
    });
    const data = await resp.json();
    if (!resp.ok) throw new Error(data.error || 'Update failed');
    _bcShowResult('bc-update-result', `✅ <b>${domain}</b> updated to <b>${ip}</b><br>TX: <code>${data.txHash.slice(0,18)}…</code>`);
    // Refresh the On-chain Record panel if this domain matches current page
    try { const h = new URL(currentUrl).hostname; if (h === domain) loadOnChainRecord(h); } catch(_) {}
  } catch (e) {
    _bcShowResult('bc-update-result', `❌ ${e.message}`, true);
  } finally { btn.disabled = false; btn.textContent = 'Update Record'; }
});

/* Revoke / Delete */
document.getElementById('bc-delete-btn')?.addEventListener('click', async () => {
  const domain = document.getElementById('bc-del-domain').value.trim();
  if (!domain) return _bcShowResult('bc-delete-result', 'Please enter a domain name.', true);
  if (!confirm(`Are you sure you want to revoke "${domain}"? This is irreversible.`)) return;
  const btn = document.getElementById('bc-delete-btn');
  btn.disabled = true; btn.textContent = 'Revoking…';
  try {
    const resp = await fetch(`${BLOCKCHAIN_API_URL}/revoke`, {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ domain }),
    });
    const data = await resp.json();
    if (!resp.ok) throw new Error(data.error || 'Revoke failed');
    _bcShowResult('bc-delete-result', `🗑️ <b>${domain}</b> has been revoked.<br>TX: <code>${data.txHash.slice(0,18)}…</code>`);
    // Refresh the On-chain Record panel if this domain matches current page
    try { const h = new URL(currentUrl).hostname; if (h === domain) loadOnChainRecord(h); } catch(_) {}
  } catch (e) {
    _bcShowResult('bc-delete-result', `❌ ${e.message}`, true);
  } finally { btn.disabled = false; btn.textContent = 'Revoke Domain'; }
});

// Refresh stats every 5 seconds
setInterval(loadStatistics, 5000);
