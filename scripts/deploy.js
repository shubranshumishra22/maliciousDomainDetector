const hre = require("hardhat");

async function main() {
  console.log("🚀 Deploying DomainRegistry ...");

  const DomainRegistry = await hre.ethers.getContractFactory("DomainRegistry");
  const registry = await DomainRegistry.deploy();
  await registry.waitForDeployment();

  const address = await registry.getAddress();
  console.log(`✅ DomainRegistry deployed at: ${address}`);

  // Write address to .env-style file so the resolver can pick it up
  const fs = require("fs");
  const envLine = `REGISTRY_ADDRESS=${address}\n`;
  fs.writeFileSync("deployed-address.txt", envLine);
  console.log("📄 Address written to deployed-address.txt");
}

main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
