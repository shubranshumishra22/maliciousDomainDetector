/**
 * Blockchain Domain Resolver API
 * Express + ethers v6 — talks to the DomainRegistry smart contract
 *
 * ENV vars:
 *   RPC_URL          (default http://127.0.0.1:8545)
 *   PORT             (default 3000)
 *   REGISTRY_ADDRESS (required — written by deploy.js)
 *   PRIVATE_KEY      (default Hardhat account #0)
 */

require("dotenv").config();
const express = require("express");
const cors = require("cors");
const { ethers } = require("ethers");
const fs = require("fs");
const path = require("path");

// ── Config ──────────────────────────────────────────────────────────────
const RPC_URL = process.env.RPC_URL || "http://127.0.0.1:8545";
const PORT = parseInt(process.env.PORT || "3000", 10);
const DEFAULT_KEY =
  "0xac0974bec39a17e36ba4a6b4d238ff944bacb478cbed5efcae784d7bf4f2ff80"; // Hardhat #0
const PRIVATE_KEY = process.env.PRIVATE_KEY || DEFAULT_KEY;

// Load registry address
function loadRegistryAddress() {
  if (process.env.REGISTRY_ADDRESS) return process.env.REGISTRY_ADDRESS;
  const addrFile = path.join(__dirname, "..", "deployed-address.txt");
  if (fs.existsSync(addrFile)) {
    return fs.readFileSync(addrFile, "utf8").split("=")[1].trim();
  }
  return null;
}

// Load ABI from Hardhat artifacts
function loadABI() {
  const artifactPath = path.join(
    __dirname, "..", "artifacts", "contracts",
    "DomainRegistry.sol", "DomainRegistry.json"
  );
  if (!fs.existsSync(artifactPath)) {
    console.error("❌ ABI not found. Run `npx hardhat compile` first.");
    process.exit(1);
  }
  return JSON.parse(fs.readFileSync(artifactPath, "utf8")).abi;
}

// ── Bootstrap ───────────────────────────────────────────────────────────
const REGISTRY_ADDRESS = loadRegistryAddress();
if (!REGISTRY_ADDRESS) {
  console.error("❌ REGISTRY_ADDRESS not set. Deploy the contract first.");
  process.exit(1);
}

const abi = loadABI();
const provider = new ethers.JsonRpcProvider(RPC_URL);
const wallet = new ethers.Wallet(PRIVATE_KEY, provider);
const registry = new ethers.Contract(REGISTRY_ADDRESS, abi, wallet);

const app = express();
app.use(cors());
app.use(express.json());

// ── Routes ──────────────────────────────────────────────────────────────

/** GET / — API info */
app.get("/", (_req, res) => {
  res.json({
    service: "Blockchain Domain Resolver API",
    version: "1.0.0",
    endpoints: {
      "GET  /":                "This info",
      "GET  /health":          "Health check (chainId, rpcUrl)",
      "GET  /resolve/:domain": "Resolve a domain record",
      "POST /register":        "Register a new domain",
      "POST /update":          "Update domain IP / TTL",
      "POST /transfer":        "Transfer domain ownership",
      "POST /revoke":          "Revoke (delete) a domain",
    },
    registry: REGISTRY_ADDRESS,
  });
});

/** GET /health */
app.get("/health", async (_req, res) => {
  try {
    const network = await provider.getNetwork();
    res.json({
      status: "ok",
      chainId: Number(network.chainId),
      rpcUrl: RPC_URL,
      registry: REGISTRY_ADDRESS,
    });
  } catch (err) {
    res.status(503).json({ status: "error", message: err.message });
  }
});

/** GET /resolve/:domain */
app.get("/resolve/:domain", async (req, res) => {
  try {
    const domain = req.params.domain;
    const [owner, ip, ttl, registeredAt, exists] = await registry.getRecord(domain);
    res.json({
      domain,
      owner,
      ip,
      ttl: Number(ttl),
      registeredAt: Number(registeredAt),
      exists,
    });
  } catch (err) {
    res.status(500).json({ error: err.reason || err.message });
  }
});

/** POST /register */
app.post("/register", async (req, res) => {
  try {
    const { domain, ip, ttl, privateKey } = req.body;
    if (!domain || !ip) return res.status(400).json({ error: "domain and ip are required" });

    const signer = privateKey ? new ethers.Wallet(privateKey, provider) : wallet;
    const reg = registry.connect(signer);

    const tx = await reg.registerDomain(domain, ip, ttl || 3600);
    const receipt = await tx.wait();
    res.json({ success: true, txHash: receipt.hash, domain, ip, ttl: ttl || 3600 });
  } catch (err) {
    res.status(500).json({ error: err.reason || err.message });
  }
});

/** POST /update */
app.post("/update", async (req, res) => {
  try {
    const { domain, newIp, newTtl, privateKey } = req.body;
    if (!domain || !newIp) return res.status(400).json({ error: "domain and newIp are required" });

    const signer = privateKey ? new ethers.Wallet(privateKey, provider) : wallet;
    const reg = registry.connect(signer);

    const tx = await reg.updateDomain(domain, newIp, newTtl || 3600);
    const receipt = await tx.wait();
    res.json({ success: true, txHash: receipt.hash });
  } catch (err) {
    res.status(500).json({ error: err.reason || err.message });
  }
});

/** POST /transfer */
app.post("/transfer", async (req, res) => {
  try {
    const { domain, newOwner, privateKey } = req.body;
    if (!domain || !newOwner) return res.status(400).json({ error: "domain and newOwner required" });

    const signer = privateKey ? new ethers.Wallet(privateKey, provider) : wallet;
    const reg = registry.connect(signer);

    const tx = await reg.transferDomain(domain, newOwner);
    const receipt = await tx.wait();
    res.json({ success: true, txHash: receipt.hash });
  } catch (err) {
    res.status(500).json({ error: err.reason || err.message });
  }
});

/** POST /revoke */
app.post("/revoke", async (req, res) => {
  try {
    const { domain, privateKey } = req.body;
    if (!domain) return res.status(400).json({ error: "domain is required" });

    const signer = privateKey ? new ethers.Wallet(privateKey, provider) : wallet;
    const reg = registry.connect(signer);

    const tx = await reg.revokeDomain(domain);
    const receipt = await tx.wait();
    res.json({ success: true, txHash: receipt.hash });
  } catch (err) {
    res.status(500).json({ error: err.reason || err.message });
  }
});

// ── Start ───────────────────────────────────────────────────────────────
app.listen(PORT, () => {
  console.log(`🔗 Resolver API running → http://localhost:${PORT}`);
  console.log(`   Registry: ${REGISTRY_ADDRESS}`);
  console.log(`   RPC:      ${RPC_URL}`);
});
