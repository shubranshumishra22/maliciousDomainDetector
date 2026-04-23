/**
 * Demo: Resolve a domain from the local blockchain
 * Usage: REGISTRY_ADDRESS=0x... node scripts/demo-resolve.js [domain]
 */
require("dotenv").config();
const { ethers } = require("ethers");
const fs = require("fs");
const path = require("path");

const RPC_URL = process.env.RPC_URL || "http://127.0.0.1:8545";

async function main() {
  const domain = process.argv[2] || "example.eth";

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

  const artifact = JSON.parse(
    fs.readFileSync(
      path.join(__dirname, "..", "artifacts", "contracts", "DomainRegistry.sol", "DomainRegistry.json"),
      "utf8"
    )
  );

  const provider = new ethers.JsonRpcProvider(RPC_URL);
  const registry = new ethers.Contract(registryAddress, artifact.abi, provider);

  console.log(`🔍 Resolving domain: ${domain}`);
  const [owner, ip, ttl, registeredAt, exists] = await registry.getRecord(domain);

  console.log(JSON.stringify({
    domain,
    owner,
    ip,
    ttl: Number(ttl),
    registeredAt: Number(registeredAt),
    exists,
  }, null, 2));
}

main().catch((err) => {
  console.error("❌", err.message || err);
  process.exit(1);
});
