/**
 * Background Service Worker - Monitors URLs and Checks for Malicious Domains
 */

// API Configuration
const API_URL = 'http://localhost:5000';
const CHECK_INTERVAL = 1000; // Check every second

// Cache for checked URLs (to avoid redundant API calls)
const urlCache = new Map();
const CACHE_DURATION = 5 * 60 * 1000; // 5 minutes

// Statistics
let stats = {
  totalChecked: 0,
  blocked: 0,
  suspicious: 0,
  safe: 0,
  lastCheck: null
};

// Load stats from storage
chrome.storage.local.get(['stats'], (result) => {
  if (result.stats) {
    stats = result.stats;
  }
});

/**
 * Check URL with ML API
 */
async function checkURL(url) {
  try {
    // Check cache first
    const cached = urlCache.get(url);
    if (cached && Date.now() - cached.timestamp < CACHE_DURATION) {
      console.log('🔵 Cache hit:', url);
      return cached.result;
    }

    console.log('🔍 Checking URL:', url);
    
    const response = await fetch(`${API_URL}/predict`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({ url })
    });

    if (!response.ok) {
      throw new Error(`API returned ${response.status}`);
    }

    const result = await response.json();
    
    // Cache result
    urlCache.set(url, {
      result,
      timestamp: Date.now()
    });

    // Clean old cache entries (keep last 100)
    if (urlCache.size > 100) {
      const firstKey = urlCache.keys().next().value;
      urlCache.delete(firstKey);
    }

    // Update stats
    stats.totalChecked++;
    stats.lastCheck = new Date().toISOString();
    
    if (result.status === 'malicious') {
      stats.blocked++;
    } else if (result.status === 'suspicious') {
      stats.suspicious++;
    } else {
      stats.safe++;
    }

    // Save stats
    chrome.storage.local.set({ stats });

    return result;
  } catch (error) {
    console.error('Error checking URL:', error);
    return {
      error: true,
      message: error.message,
      status: 'unknown'
    };
  }
}

/**
 * Handle navigation to new URL
 */
chrome.tabs.onUpdated.addListener(async (tabId, changeInfo, tab) => {
  // Only check when URL changes and page is loading
  if (changeInfo.url || (changeInfo.status === 'loading' && tab.url)) {
    const url = changeInfo.url || tab.url;
    
    // Skip chrome:// and other internal URLs
    if (!url.startsWith('http://') && !url.startsWith('https://')) {
      return;
    }

    console.log('📍 Tab navigation detected:', url);
    
    // Check URL
    const result = await checkURL(url);
    
    // Send result to content script
    try {
      await chrome.tabs.sendMessage(tabId, {
        action: 'urlChecked',
        url,
        result
      });
    } catch (error) {
      // Content script might not be ready yet
      console.log('Content script not ready:', error.message);
    }

    // Update badge
    updateBadge(tabId, result.status);

    // Show notification for malicious sites
    if (result.status === 'malicious') {
      chrome.notifications.create({
        type: 'basic',
        iconUrl: 'icons/icon128.png',
        title: 'Malicious Website Detected!',
        message: `${url}\n\nPrediction: ${result.prediction}\nConfidence: ${(result.confidence * 100).toFixed(1)}%`,
        priority: 2
      });
    }
  }
});

/**
 * Update extension badge based on status
 */
function updateBadge(tabId, status) {
  let color, text;
  
  switch (status) {
    case 'malicious':
      color = '#DC2626'; // Red
      text = '!';
      break;
    case 'suspicious':
      color = '#F59E0B'; // Orange
      text = '?';
      break;
    case 'safe':
      color = '#10B981'; // Green
      text = '✓';
      break;
    default:
      color = '#6B7280'; // Gray
      text = '';
  }

  chrome.action.setBadgeText({ text, tabId });
  chrome.action.setBadgeBackgroundColor({ color, tabId });
}

/**
 * Handle messages from popup or content script
 */
chrome.runtime.onMessage.addListener((request, sender, sendResponse) => {
  if (request.action === 'checkURL') {
    checkURL(request.url).then(sendResponse);
    return true; // Keep channel open for async response
  }
  
  if (request.action === 'getStats') {
    sendResponse({ stats });
    return true;
  }
  
  if (request.action === 'clearCache') {
    urlCache.clear();
    console.log('✅ Cache cleared');
    sendResponse({ success: true, message: 'Cache cleared successfully' });
    return true;
  }
  
  if (request.action === 'clearStats') {
    stats = {
      totalChecked: 0,
      blocked: 0,
      suspicious: 0,
      safe: 0,
      lastCheck: null
    };
    chrome.storage.local.set({ stats }, () => {
      console.log('✅ Statistics cleared');
      sendResponse({ success: true, message: 'Statistics cleared successfully' });
    });
    return true;
  }
  
  if (request.action === 'getCurrentTab') {
    chrome.tabs.query({ active: true, currentWindow: true }, (tabs) => {
      if (tabs[0]) {
        checkURL(tabs[0].url).then((result) => {
          sendResponse({ 
            url: tabs[0].url,
            result 
          });
        });
      } else {
        sendResponse({ error: 'No active tab' });
      }
    });
    return true; // Keep channel open
  }
});

/**
 * Handle extension installation
 */
chrome.runtime.onInstalled.addListener((details) => {
  if (details.reason === 'install') {
    console.log('✅ Malicious Domain Detector installed!');
    
    // Open welcome page
    chrome.tabs.create({
      url: 'popup.html'
    });
  }
});

console.log('🚀 Malicious Domain Detector background service started');
