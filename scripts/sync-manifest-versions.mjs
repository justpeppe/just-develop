// Syncs package.json version into all client plugin manifests and marketplace.json.
import { readFileSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const root = join(dirname(fileURLToPath(import.meta.url)), "..");
const version = JSON.parse(readFileSync(join(root, "package.json"), "utf8")).version;

const manifests = [
  ".antigravity-plugin/plugin.json",
  ".claude-plugin/plugin.json",
  ".codex-plugin/plugin.json",
];

for (const rel of manifests) {
  const path = join(root, rel);
  const data = JSON.parse(readFileSync(path, "utf8"));
  if (data.version !== version) {
    data.version = version;
    writeFileSync(path, JSON.stringify(data, null, 2) + "\n", "utf8");
  }
}

const marketPath = join(root, ".claude-plugin/marketplace.json");
const market = JSON.parse(readFileSync(marketPath, "utf8"));
let changed = false;
for (const entry of market.plugins ?? []) {
  if (entry.version !== version) {
    entry.version = version;
    changed = true;
  }
}
if (changed) {
  writeFileSync(marketPath, JSON.stringify(market, null, 2) + "\n", "utf8");
}

console.log(`sync-manifest-versions: ok (${version}).`);
