import { cpSync, mkdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { execFileSync } from "node:child_process";
import path from "node:path";
import { fileURLToPath } from "node:url";

export function createBuildInfo({ version, branch, commit, builtAt }) {
  return { version, branch, commit, builtAt };
}

function gitValue(args, fallback) {
  try {
    return execFileSync("git", args, { encoding: "utf8" }).trim() || fallback;
  } catch {
    return fallback;
  }
}

export function buildExtension(root = process.cwd()) {
  const manifest = JSON.parse(readFileSync(path.join(root, "manifest.json"), "utf8"));
  const info = createBuildInfo({
    version: manifest.version,
    branch: gitValue(["branch", "--show-current"], "detached"),
    commit: gitValue(["rev-parse", "--short=12", "HEAD"], "unknown"),
    builtAt: new Date().toISOString()
  });
  const output = path.join(root, "dist");
  rmSync(output, { recursive: true, force: true });
  mkdirSync(output, { recursive: true });
  for (const entry of ["manifest.json", "extension", "content", "sidebar"]) {
    cpSync(path.join(root, entry), path.join(output, entry), { recursive: true });
  }
  writeFileSync(
    path.join(output, "extension", "build-info.js"),
    "globalThis.CLEA_BUILD_INFO = Object.freeze(" + JSON.stringify(info) + ");\n",
    "utf8"
  );
  return { output, info };
}

const invokedPath = process.argv[1] ? path.resolve(process.argv[1]) : "";
if (invokedPath === fileURLToPath(import.meta.url)) {
  const result = buildExtension();
  process.stdout.write("CLEA build created: " + result.output + "\n" +
    JSON.stringify(result.info, null, 2) + "\n");
}