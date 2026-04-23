#!/usr/bin/env bash
# ──────────────────────────────────────────────────────────────
#  start-all-services.sh
#  Launches every service needed for the full stack:
#    1. Hardhat local node
#    2. Smart-contract deploy
#    3. Node resolver API  (port 3000)
#    4. Existing ML API    (port 5000)
#    5. Threat Detection   (port 5001)
#
#  Usage:
#    chmod +x start-all-services.sh
#    ./start-all-services.sh
# ──────────────────────────────────────────────────────────────
set -e

ROOT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT_DIR"

# Colors
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
NC='\033[0m'

cleanup() {
  echo -e "\n${YELLOW}Shutting down services…${NC}"
  kill $PID_HARDHAT $PID_RESOLVER $PID_ML $PID_THREAT 2>/dev/null || true
  exit 0
}
trap cleanup SIGINT SIGTERM

# ── 1. Install npm deps (if needed) ──────────────────────────
if [ ! -d "node_modules" ]; then
  echo -e "${CYAN}📦 Installing npm dependencies…${NC}"
  npm install
fi

# ── 2. Compile contracts ─────────────────────────────────────
echo -e "${CYAN}🔨 Compiling Solidity contracts…${NC}"
npx hardhat compile

# ── 3. Start Hardhat local node ──────────────────────────────
echo -e "${CYAN}⛓  Starting Hardhat node (port 8545)…${NC}"
npx hardhat node > /dev/null 2>&1 &
PID_HARDHAT=$!
sleep 3   # give the node time to boot

# ── 4. Deploy contract ───────────────────────────────────────
echo -e "${CYAN}🚀 Deploying DomainRegistry…${NC}"
npx hardhat run scripts/deploy.js --network localhost

# ── 5. Start resolver API ────────────────────────────────────
echo -e "${CYAN}🔗 Starting Resolver API (port 3000)…${NC}"
node scripts/resolver-server.js &
PID_RESOLVER=$!
sleep 1

# ── 6. Start existing ML API ─────────────────────────────────
echo -e "${CYAN}🤖 Starting ML API (port 5000)…${NC}"
cd "$ROOT_DIR/src"
python app.py &
PID_ML=$!
cd "$ROOT_DIR"
sleep 2

# ── 7. Start threat-detection API ────────────────────────────
echo -e "${CYAN}🛡  Starting Threat Detection API (port 5001)…${NC}"
cd "$ROOT_DIR/threat-detection"
if [ -f ".env" ]; then
  set -a; source .env; set +a
fi
python app.py &
PID_THREAT=$!
cd "$ROOT_DIR"

echo ""
echo -e "${GREEN}════════════════════════════════════════════════════${NC}"
echo -e "${GREEN}  ALL SERVICES RUNNING${NC}"
echo -e "${GREEN}════════════════════════════════════════════════════${NC}"
echo -e "  Hardhat node    → http://127.0.0.1:8545"
echo -e "  Resolver API    → http://localhost:3000"
echo -e "  ML API          → http://localhost:5000"
echo -e "  Threat API      → http://localhost:5001"
echo ""
echo -e "${YELLOW}  Chrome Extension:${NC}"
echo -e "    1. Open chrome://extensions"
echo -e "    2. Enable 'Developer mode'"
echo -e "    3. Click 'Load unpacked' → select the ${CYAN}extension/${NC} folder"
echo ""
echo -e "  Press ${YELLOW}Ctrl+C${NC} to stop all services."
echo -e "${GREEN}════════════════════════════════════════════════════${NC}"

wait
