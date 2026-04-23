/**
 * Demo: Register a domain on the local blockchain
 * Usage: REGISTRY_ADDRESS=0x... node scripts/demo-register.js [domain] [ip] [ttl]
 */
require("dotenv").config();
const { ethers } = require("ethers");
const fs = require("fs");
const path = require("path");

const RPC_URL = process.env.RPC_URL || "http://127.0.0.1:8545";
const PRIVATE_KEY = process.env.PRIVATE_KEY || "0xac0974bec39a17e36ba4a6b4d238ff944bacb478cbed5efcae784d7bf4f2ff80"; // Hardhat account #0

async function main() {
  const domain = process.argv[2] || "example.eth";
  const ip = process.argv[3] || "192.168.1.100";
  const ttl = parseInt(process.argv[4] || "3600", 10);

  // Load registry address
  let registryAddress = process.env.REGISTRY_ADDRESS;
  if (!registryAddress) {
    const addrFile = path.join(__dirname, "..", "deployed-address.txt");
    if (fs.existsSync(addrFile)) {
      const content = fs.readFileSync(addrFile, "utf8");
      registryAddress = content.split("=")[1].trim();
    }
  }
  if (!registryAddress) {
    console.error("❌ REGISTRY_ADDRESS not set. Deploy first.");
    process.exit(1);
  }

  // Load ABI
  const artifact = JSON.parse(
    fs.readFileSync(
      path.join(__dirname, "..", "artifacts", "contracts", "DomainRegistry.sol", "DomainRegistry.json"),
      "utf8"
    )
  );

  const provider = new ethers.JsonRpcProvider(RPC_URL);
  const wallet = new ethers.Wallet(PRIVATE_KEY, provider);
  const registry = new ethers.Contract(registryAddress, artifact.abi, wallet);

  console.log(`📝 Registering domain: ${domain}  →  ${ip}  (TTL ${ttl}s)`);
  const tx = await registry.registerDomain(domain, ip, ttl);
  const receipt = await tx.wait();
  console.log(`✅ Registered in tx ${receipt.hash}`);
}

main().catch((err) => {
  console.error("❌", err.message || err);
  process.exit(1);
});
