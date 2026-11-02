/* Export the locked MBANI vector as Windows packaging assets; no runtime dependency. */
"use strict";

const fs = require("node:fs");
const path = require("node:path");
const crypto = require("node:crypto");
const sharp = require("sharp");

const root = path.resolve(__dirname, "..");
const output = path.join(root, "desktop", "assets");
const sourcePath = "frontend/assets/mbani-icon.svg";
const source = fs.readFileSync(path.join(root, sourcePath));
const hash = (buffer) => crypto.createHash("sha256").update(buffer).digest("hex");
const lock = JSON.parse(fs.readFileSync(path.join(root, "frontend/assets/BRAND_LOCK.json"), "utf8"));
if (hash(source) !== lock.assets["mbani-icon.svg"]) throw new Error("The locked MBANI symbol hash does not match.");

const sizes = [16, 20, 24, 32, 40, 48, 64, 96, 128, 256];

// Classic 32-bit DIB frames work in both NSIS and the Windows shell, including
// alpha transparency and a DWORD-aligned AND mask for older icon readers.
function dib(rgba, size) {
  const stride = Math.ceil(size / 32) * 4;
  const pixels = size * size * 4;
  const result = Buffer.alloc(40 + pixels + stride * size);
  result.writeUInt32LE(40, 0);
  result.writeInt32LE(size, 4);
  result.writeInt32LE(size * 2, 8);
  result.writeUInt16LE(1, 12);
  result.writeUInt16LE(32, 14);
  result.writeUInt32LE(pixels, 20);
  for (let y = 0; y < size; y++) {
    for (let x = 0; x < size; x++) {
      const input = (y * size + x) * 4;
      const target = 40 + ((size - y - 1) * size + x) * 4;
      result[target] = rgba[input + 2];
      result[target + 1] = rgba[input + 1];
      result[target + 2] = rgba[input];
      result[target + 3] = rgba[input + 3];
      if (rgba[input + 3] === 0) {
        result[40 + pixels + (size - y - 1) * stride + (x >> 3)] |= 0x80 >> (x & 7);
      }
    }
  }
  return result;
}

async function main() {
  fs.mkdirSync(output, { recursive: true });
  // Add only a neutral square backing and clear space. The source symbol's
  // paths, gradients, colours and aspect ratio are rendered without edits.
  const tile = Buffer.from('<svg xmlns="http://www.w3.org/2000/svg" width="1024" height="1024"><rect x="12" y="12" width="1000" height="1000" rx="190" fill="#191c1f" stroke="#454b52" stroke-width="6"/></svg>');
  const symbol = await sharp(source, { density: 300 }).resize({ height: 820 }).png().toBuffer();
  const metadata = await sharp(symbol).metadata();
  const png = await sharp(tile).composite([{ input: symbol, left: Math.round((1024 - metadata.width) / 2), top: 102 }]).png().toBuffer();
  const frames = [];
  for (const size of sizes) {
    const rgba = await sharp(png).resize(size, size, { kernel: "lanczos3" }).ensureAlpha().raw().toBuffer();
    frames.push(dib(rgba, size));
  }
  const directory = Buffer.alloc(6 + 16 * frames.length);
  directory.writeUInt16LE(1, 2);
  directory.writeUInt16LE(frames.length, 4);
  let offset = directory.length;
  frames.forEach((frame, index) => {
    const entry = 6 + index * 16;
    directory[entry] = directory[entry + 1] = sizes[index] === 256 ? 0 : sizes[index];
    directory.writeUInt16LE(1, entry + 4);
    directory.writeUInt16LE(32, entry + 6);
    directory.writeUInt32LE(frame.length, entry + 8);
    directory.writeUInt32LE(offset, entry + 12);
    offset += frame.length;
  });
  const ico = Buffer.concat([directory, ...frames]);
  fs.writeFileSync(path.join(output, "mbani-academy.png"), png);
  fs.writeFileSync(path.join(output, "mbani-academy.ico"), ico);
  const manifest = {
    source: sourcePath,
    source_sha256: hash(source),
    source_revision: lock.icon_source_revision,
    treatment: "Original silver symbol, proportionately scaled with clear space on a neutral dark rounded square; source bytes unchanged.",
    sizes,
    format: "32-bit BGRA DIB frames with alpha and AND masks",
    renderer: { sharp: sharp.versions.sharp, vips: sharp.versions.vips },
    png: { file: "mbani-academy.png", width: 1024, height: 1024, sha256: hash(png) },
    ico: { file: "mbani-academy.ico", sha256: hash(ico) },
  };
  fs.writeFileSync(path.join(output, "icon-manifest.json"), JSON.stringify(manifest, null, 2) + "\n");
  console.log(JSON.stringify(manifest, null, 2));
}

main().catch((error) => { console.error(error.message); process.exitCode = 1; });
