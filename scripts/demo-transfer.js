/**
 * Demo: Transfer domain ownership
 * Usage: REGISTRY_ADDRESS=0x... node scripts/demo-transfer.js [domain] [newOwnerAddress]
 */
require("dotenv").config();
const { ethers } = require("ethers");
const fs = require("fs");
const path = require("path");

const RPC_URL = process.env.RPC_URL || "http://127.0.0.1:8545";
const PRIVATE_KEY = process.env.PRIVATE_KEY || "0xac0974bec39a17e36ba4a6b4d238ff944bacb478cbed5efcae784d7bf4f2ff80";

async function main() {
  const domain = process.argv[2] || "example.eth";
  // Hardhat account #1 as default new owner
  const newOwner = process.argv[3] || "0x70997970C51812dc3A010C7d01b50e0d17dc79C8";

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

  console.log(`🔀 Transferring ${domain} → ${newOwner}`);
  const tx = await registry.transferDomain(domain, newOwner);
  await tx.wait();
  console.log("✅ Transferred");
}

main().catch((err) => { console.error("❌", err.message || err); process.exit(1); });
