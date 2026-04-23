# 🛡️ Malicious Domain Detector - Browser Extension

A real-time browser extension that protects you from malicious websites using AI-powered domain classification.

## 🎯 Features

- **Real-Time Protection**: Automatically checks every URL you visit
- **Smart Caching**: Reduces API calls with 5-minute result caching
- **Visual Warnings**: Prominent banners for malicious and suspicious sites
- **Live Dashboard**: View current page status and browsing statistics
- **Desktop Notifications**: Get alerts about dangerous websites
- **Color-Coded Badges**: Quick visual status on extension icon
- **Low Latency**: <50ms classification with intelligent caching

## 📋 Requirements

- Chrome or Edge browser (Manifest V3 compatible)
- Malicious Domain Detection API running on `http://localhost:5000`
- Python 3.11+ with Flask API server

## 🚀 Quick Start

### 1. Start the API Server

```bash
cd c:\Users\harsh\OneDrive\Desktop\ProMajor-ML
python src/app.py
```

Wait for: `✓ Flask API running on http://127.0.0.1:5000`

### 2. Load the Extension

#### Chrome:
1. Open `chrome://extensions/`
2. Enable **Developer mode** (top-right toggle)
3. Click **Load unpacked**
4. Select folder: `c:\Users\harsh\OneDrive\Desktop\ProMajor-ML\extension`

#### Edge:
1. Open `edge://extensions/`
2. Enable **Developer mode** (left sidebar)
3. Click **Load unpacked**
4. Select folder: `c:\Users\harsh\OneDrive\Desktop\ProMajor-ML\extension`

### 3. Pin the Extension

Click the puzzle icon in browser toolbar → Pin "Domain Detector"

## 🎨 Extension Components

### Background Service Worker (`scripts/background.js`)
- Monitors all tab URL changes via `chrome.tabs.onUpdated`
- Sends URLs to API at `http://localhost:5000/predict`
- Caches results for 5 minutes to reduce API load
- Updates badge with color-coded status:
  - 🟢 Green "SAFE" - Legitimate domain
  - 🟡 Yellow "SUSP" - Suspicious activity
  - 🔴 Red "MAL" - Malicious detected
- Tracks statistics: total checked, blocked, suspicious, safe
- Shows desktop notifications for threats

### Content Script (`scripts/content.js`)
- Injects warning banners at top of malicious pages
- Creates page overlays for dangerous sites
- Provides action buttons:
  - **Leave Site**: Navigate away to safety
  - **Proceed Anyway**: User override (records decision)
- Animated banner slide-down effect

### Popup Dashboard (`popup.html` + `scripts/popup.js`)
- Shows current page classification
- Displays confidence score and feature completeness
- Shows classification latency
- Statistics grid with 4 cards:
  - Safe Domains (green)
  - Suspicious (yellow)
  - Blocked (red)
  - Total Checked (blue)
- Manual "Check Now" button
- Clear cache functionality
- API connection indicator

## 🎯 Usage Examples

### Automatic Checking
Simply browse normally. The extension checks every new URL automatically.

### Manual Check
1. Click extension icon in toolbar
2. View current page status
3. Click "Check Now" to force recheck
4. See confidence score and completeness

### View Statistics
- Click extension icon
- See total domains checked
- View breakdown: safe/suspicious/blocked
- Statistics persist across browser sessions

### Clear Cache
- Click extension icon
- Click "Clear Cache" button
- Forces fresh checks for all URLs

## ⚙️ Configuration

### API Endpoint
To change API location, edit `scripts/background.js`:
```javascript
const API_BASE_URL = 'http://localhost:5000';  // Change this
```

### Cache Duration
To adjust cache lifetime, edit `scripts/background.js`:
```javascript
const CACHE_DURATION = 5 * 60 * 1000;  // 5 minutes in milliseconds
```

### Notification Settings
Enable/disable notifications in `scripts/background.js`:
```javascript
// Comment out to disable notifications
chrome.notifications.create({
    // ...
});
```

## 🐛 Troubleshooting

### Extension Not Loading
- **Error**: "Manifest version not supported"
  - **Solution**: Update Chrome/Edge to latest version (Manifest V3 required)
- **Error**: "Invalid manifest"
  - **Solution**: Check `manifest.json` syntax, ensure all files exist

### No Classifications Showing
- **Issue**: Badge stays gray, no status displayed
  - **Check**: Is Flask API running? Visit `http://localhost:5000/health`
  - **Check**: Browser console for CORS errors (F12 → Console tab)
  - **Check**: Background service worker console:
    1. Go to `chrome://extensions/`
    2. Click "service worker" link under extension
    3. Check for error messages

### API Connection Failed
- **Error in popup**: "⚠️ API connection failed"
  - **Solution**: Start Flask API: `python src/app.py`
  - **Solution**: Check firewall allows localhost:5000
  - **Solution**: Verify CORS enabled in Flask app

### Warnings Not Appearing
- **Issue**: Malicious sites load without warning
  - **Check**: Content script injected? (F12 → Elements → Look for `#malicious-warning-banner`)
  - **Check**: Extension has permissions? (Reload extension)
  - **Solution**: Hard refresh page (Ctrl+Shift+R)

### Cache Not Clearing
- **Issue**: "Clear Cache" button doesn't work
  - **Solution**: Check background service worker console for errors
  - **Solution**: Reload extension and try again

### High API Latency
- **Issue**: Slow page loading with extension enabled
  - **Solution**: Cache is working? Check statistics growth
  - **Solution**: Use `/batch_predict` endpoint for multiple URLs
  - **Solution**: Increase cache duration to reduce API calls

## 📊 Technical Details

### Permissions Required
- `activeTab`: Access current tab information
- `tabs`: Monitor tab URL changes
- `storage`: Persist statistics and cache
- `notifications`: Show desktop alerts
- `webRequest`: Intercept navigation events
- `<all_urls>`: Check any domain

### Storage Usage
- Cache: ~1KB per URL (domain + prediction + timestamp)
- Statistics: ~100 bytes (4 counters)
- Total: <1MB for typical usage

### Performance
- Classification: 15-45ms (API latency)
- Cache hit: <1ms (no API call)
- Cache size: 5 minutes * average browsing rate
- Memory: ~2-5MB (typical)

### Security Considerations
- All API calls use HTTP (localhost only)
- No data sent to external servers
- Cache stored locally in browser
- User can override warnings (tracked)

## 🧪 Testing

### Test Malicious Detection
Navigate to a known malicious domain (use your dataset):
```
http://example-malicious-site.com
```
Expected: Red warning banner, notification, popup shows "Malicious"

### Test Suspicious Detection
Navigate to a suspicious URL:
```
http://example-suspicious-site.com
```
Expected: Yellow warning banner, popup shows "Suspicious"

### Test Safe Sites
Navigate to legitimate sites:
```
https://google.com
https://github.com
```
Expected: Green badge, popup shows "Safe"

### Test Cache
1. Visit a URL
2. Note classification latency in popup
3. Refresh page (F5)
4. Check latency again - should be much faster

### Test Statistics
1. Browse 10+ different URLs
2. Click extension icon
3. Verify statistics update correctly
4. Check "Total Checked" matches browsing

## 🔧 Development

### Reload After Changes
1. Go to `chrome://extensions/`
2. Click reload icon under extension
3. Hard refresh any open tabs (Ctrl+Shift+R)

### Debug Background Worker
1. Go to `chrome://extensions/`
2. Click "service worker" link
3. View console logs and errors

### Debug Content Script
1. Open page with injected warning
2. Press F12 → Console tab
3. Filter by "content.js"

### Debug Popup
1. Right-click extension icon
2. Select "Inspect popup"
3. DevTools opens for popup

## 📦 File Structure

```
extension/
├── manifest.json           # Extension configuration (Manifest V3)
├── popup.html              # Popup dashboard UI
├── INSTALLATION.md         # Detailed setup guide
├── README.md               # This file
├── create_icons.py         # Icon generator script
├── icons/
│   ├── icon16.png          # Toolbar icon
│   ├── icon32.png          # Extension page icon
│   ├── icon48.png          # Extensions management
│   └── icon128.png         # Chrome Web Store
├── scripts/
│   ├── background.js       # Service worker (249 lines)
│   ├── content.js          # Warning injection
│   └── popup.js            # Popup logic
└── styles/
    ├── popup.css           # Popup styling
    └── content.css         # Warning banner styling
```

## 📈 Statistics Tracking

The extension tracks:
- **Total Checked**: All unique URLs analyzed
- **Safe Domains**: Legitimate sites (confidence ≥ 65%)
- **Suspicious**: Medium-risk sites (35% ≤ confidence < 65%)
- **Blocked**: High-risk malicious sites (confidence < 35% or malicious prediction)

Statistics persist across:
- Browser restarts
- Extension reloads
- System reboots

## 🎓 Educational Use

This extension demonstrates:
- Real-time ML inference in browser extensions
- Chrome Extension Manifest V3 best practices
- Service worker architecture
- Content script injection
- Chrome Storage API
- Chrome Notifications API
- Badge updates and visual feedback
- Caching strategies for API optimization

## 🤝 Integration with Main System

The extension integrates with:
1. **Flask API** (`src/app.py`): `/predict` endpoint for classification
2. **ML Model** (`models/malicious_domain_model.pkl`): Neural network backend
3. **Feature Extractor** (`src/feature_extractor.py`): 80+ feature computation
4. **Blockchain** (optional): Can be extended to verify reputation

## 📝 Version History

- **v1.0.0** (Current): Initial release
  - Real-time URL monitoring
  - Warning banner injection
  - Statistics dashboard
  - Cache system
  - Desktop notifications
  - Color-coded badges

## 🚀 Future Enhancements

- [ ] Whitelist for trusted domains
- [ ] Report false positives to API
- [ ] Blockchain verification integration
- [ ] LLM reasoning for edge cases
- [ ] User feedback collection
- [ ] Export statistics as CSV
- [ ] Dark mode theme
- [ ] Multiple API endpoint support
- [ ] Chrome Web Store publication

## 📞 Support

For issues with:
- **Extension**: Check browser console and service worker logs
- **API**: Check Flask server logs in terminal
- **Model**: Retrain if accuracy drops below 95%

## ⚠️ Disclaimer

This extension is for educational and research purposes. Users should:
- Always verify warnings with additional security tools
- Report false positives to improve model accuracy
- Use alongside traditional antivirus/security software
- Understand ML predictions are probabilistic, not absolute

---

**Built with 💜 by the Malicious Domain Detection Team**

mysite.eth
IP: 192.168.1.100
TTL: 3600

Domain: example.com
IP: 93.184.216.34
TTL: 7200

Domain: mysite.eth
New IP: 10.0.0.50
New TTL: 1800

Domain: mysite.eth