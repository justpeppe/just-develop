// Fails when package.json version differs from the latest annotated v* tag.
import { readFileSync } from "node:fs";
import { execFileSync } from "node:child_process";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const root = join(dirname(fileURLToPath(import.meta.url)), "..");
const version = JSON.parse(readFileSync(join(root, "package.json"), "utf8")).version;

// A seeded tag name lets tests run without touching real tags.
const i = process.argv.indexOf("--tag-ref");
let tag = i > -1 ? process.argv[i + 1] : undefined;

if (i > -1 && !tag) {
  console.error("check-version: --tag-ref needs a value, for example --tag-ref v3.0.0");
  process.exit(1);
}

if (tag === undefined) {
  // Annotated tags only: lightweight tags have objecttype "commit".
  const out = execFileSync(
    "git",
    ["-C", root, "for-each-ref", "--sort=-v:refname", "--format=%(objecttype) %(refname:short)", "refs/tags/v*"],
    { encoding: "utf8" },
  );
  const first = out.split("\n").find((l) => l.startsWith("tag "));
  tag = first ? first.slice(4).trim() : "";
}

if (!tag) {
  console.log("check-version: no annotated v* tag yet; nothing to compare.");
  process.exit(0);
}

if (tag.replace(/^v/, "") !== version) {
  console.error(`check-version: package.json is ${version} but the latest tag is ${tag}; run npm run version or fix the tag.`);
  process.exit(1);
}

console.log(`check-version: ok, ${version} matches ${tag}.`);
