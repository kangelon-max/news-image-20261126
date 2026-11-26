// main.ts - entrypoint for "THE WORLD IN ONE DAY - Thursday 26 November 2026"
// (make.fun competition news-image-20261126).
//
// Validates entry.png (PNG signature, 1024x1024, <= 1 MiB), copies it into
// the output directory the harness passes, and writes manifest.json there:
// a codepoint-sorted file list whose sha256 values are computed from the
// file bytes. No timestamps, no randomness, no environment values appear
// in any output, so two runs write identical bytes.

import { createHash } from "node:crypto";
import { copyFileSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { join } from "node:path";

const PNG_SIGNATURE: number[] = [0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a];
const EXPECTED_WIDTH = 1024;
const EXPECTED_HEIGHT = 1024;
const MAX_BYTES = 1024 * 1024; // 1 MiB

function fail(message: string): never {
  throw new Error(`main.ts: ${message}`);
}

function main(): void {
  const outDir: string =
    process.argv[2] ?? process.env.MAKEFUN_OUTPUT_DIR ?? "out";

  const png: Buffer = readFileSync("entry.png");

  if (png.length > MAX_BYTES) {
    fail(`entry.png is ${png.length} bytes, over the 1 MiB cap`);
  }
  for (let i = 0; i < PNG_SIGNATURE.length; i++) {
    if (png[i] !== PNG_SIGNATURE[i]) {
      fail("entry.png does not start with the PNG signature");
    }
  }
  // IHDR: width and height are big-endian uint32 at byte offsets 16 and 20.
  const width = png.readUInt32BE(16);
  const height = png.readUInt32BE(20);
  if (width !== EXPECTED_WIDTH || height !== EXPECTED_HEIGHT) {
    fail(`entry.png is ${width}x${height}, expected 1024x1024`);
  }

  mkdirSync(outDir, { recursive: true });
  copyFileSync("entry.png", join(outDir, "entry.png"));

  const sha256 = createHash("sha256").update(png).digest("hex");
  const files = [{ bytes: png.length, name: "entry.png", sha256 }];
  // Sort by codepoint (plain string comparison on the file names).
  files.sort((a, b) => (a.name < b.name ? -1 : a.name > b.name ? 1 : 0));

  const manifest = JSON.stringify({ files }, null, 2) + "\n";
  writeFileSync(join(outDir, "manifest.json"), manifest);
}

main();
