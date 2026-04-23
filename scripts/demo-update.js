/**
 * Demo: Update a domain record
 * Usage: REGISTRY_ADDRESS=0x... node scripts/demo-update.js [domain] [newIp] [newTtl]
 */
require("dotenv").config();
const { ethers } = require("ethers");
const fs = require("fs");
const path = require("path");

const RPC_URL = process.env.RPC_URL || "http://127.0.0.1:8545";
const PRIVATE_KEY = process.env.PRIVATE_KEY || "0xac0974bec39a17e36ba4a6b4d238ff944bacb478cbed5efcae784d7bf4f2ff80";

async function main() {
  const domain = process.argv[2] || "example.eth";
  const newIp = process.argv[3] || "10.0.0.1";
  const newTtl = parseInt(process.argv[4] || "7200", 10);

  let registryAddress = process.env.REGISTRY_ADDRESS;
  if (!registryAddress) {
    const addrFile = path.join(__dirname, "..", "deployed-address.txt");
    if (fs.existsSync(addrFile)) {
      registryAddress = fs.readFileSync(addrFile, "utf8").split("=")[1].trim();
    }
  }
  if (!registryAddress) { console.error("❌ REGISTRY_ADDRESS not set."); process.exit(1); }

  const artifact = JSON.parse(
    fs.readFileSync(path.join(__dirname, "..", "artifacts", "contracts", "DomainRegistry.sol", "DomainRegistry.json"), "utf8")
  );

  const provider = new ethers.JsonRpcProvider(RPC_URL);
  const wallet = new ethers.Wallet(PRIVATE_KEY, provider);
  const registry = new ethers.Contract(registryAddress, artifact.abi, wallet);

  console.log(`✏️  Updating ${domain} → ${newIp} TTL=${newTtl}`);
  const tx = await registry.updateDomain(domain, newIp, newTtl);
  await tx.wait();
  console.log("✅ Updated");
}

main().catch((err) => { console.error("❌", err.message || err); process.exit(1); });
