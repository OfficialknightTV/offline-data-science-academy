/* Development-only export of unchanged MBANI artwork for native setup surfaces. */
"use strict";
const fs = require("node:fs");
const path = require("node:path");
const crypto = require("node:crypto");
const sharp = require("sharp");

const root = path.resolve(__dirname, "..");
const output = path.join(root, "desktop", "assets");
const hash = (buffer) => crypto.createHash("sha256").update(buffer).digest("hex");
const lock = JSON.parse(fs.readFileSync(path.join(root, "frontend/assets/BRAND_LOCK.json"), "utf8"));
const wordmarkPath = "frontend/assets/mbani-parent.svg";
const wordmark = fs.readFileSync(path.join(root, wordmarkPath));
if (hash(wordmark) !== lock.assets["mbani-parent.svg"]) throw new Error("Locked MBANI wordmark hash differs.");
const iconPath = "desktop/assets/mbani-academy.png";
const icon = fs.readFileSync(path.join(root, iconPath));
const iconManifest = JSON.parse(fs.readFileSync(path.join(output, "icon-manifest.json"), "utf8"));
if (hash(icon) !== iconManifest.png.sha256) throw new Error("Academy icon export hash differs.");

function bmp(rgb, width, height) {
  const stride = (width * 3 + 3) & ~3;
  const result = Buffer.alloc(54 + stride * height);
  result.write("BM", 0);
  result.writeUInt32LE(result.length, 2);
  result.writeUInt32LE(54, 10);
  result.writeUInt32LE(40, 14);
  result.writeInt32LE(width, 18);
  result.writeInt32LE(height, 22);
  result.writeUInt16LE(1, 26);
  result.writeUInt16LE(24, 28);
  result.writeUInt32LE(stride * height, 34);
  result.writeInt32LE(3780, 38);
  result.writeInt32LE(3780, 42);
  for (let y = 0; y < height; y++) for (let x = 0; x < width; x++) {
    const source = (y * width + x) * 3;
    const target = 54 + (height - y - 1) * stride + x * 3;
    result[target] = rgb[source + 2];
    result[target + 1] = rgb[source + 1];
    result[target + 2] = rgb[source];
  }
  return result;
}

async function main() {
  fs.mkdirSync(output, { recursive: true });
  const files = [];
  const write = (name, bytes, width, height) => {
    fs.writeFileSync(path.join(output, name), bytes);
    files.push({ file: name, width, height, bytes: bytes.length, sha256: hash(bytes) });
  };
  const mark = async (width) => sharp(wordmark, { density: 300 }).resize({ width }).png().toBuffer();
  const sideBackground = Buffer.from('<svg xmlns="http://www.w3.org/2000/svg" width="194" height="411"><defs><linearGradient id="background" x2="0" y2="1"><stop stop-color="#171a1d"/><stop offset="1" stop-color="#24292e"/></linearGradient></defs><rect width="194" height="411" fill="url(#background)"/><path d="M24 373 H170" stroke="#9ca3af" stroke-width="2"/></svg>');
  // Render the vector canvas and wordmark at twice the nominal control size.
  // NSIS AspectFitHeight then preserves the original artwork proportions at
  // custom installer fonts and display scaling without enlarging a tiny BMP.
  const sidePng = await sharp(sideBackground, { density: 144 }).composite([
    { input: await sharp(icon).resize(296, 296).png().toBuffer(), left: 46, top: 150 },
    { input: await mark(312), left: 38, top: 612 },
  ]).png().toBuffer();
  write("setup-sidebar.bmp", bmp(await sharp(sidePng).removeAlpha().raw().toBuffer(), 388, 822), 388, 822);

  const headerBackground = Buffer.from('<svg xmlns="http://www.w3.org/2000/svg" width="176" height="74"><rect width="176" height="74" fill="#171a1d"/><path d="M13 64 H163" stroke="#9ca3af"/></svg>');
  const headerPng = await sharp(headerBackground, { density: 144 }).composite([{ input: await mark(300), left: 26, top: 48 }]).png().toBuffer();
  write("setup-header.bmp", bmp(await sharp(headerPng).removeAlpha().raw().toBuffer(), 352, 148), 352, 148);

  const helperPng = await sharp({ create: { width: 300, height: 72, channels: 4, background: { r: 23, g: 26, b: 29, alpha: 0 } } }).composite([{ input: await mark(264), left: 18, top: 14 }]).png().toBuffer();
  write("setup-wordmark.png", helperPng, 300, 72);
  const manifest = {
    revision: "academy-setup-brand-4",
    sources: [
      { file: wordmarkPath, sha256: hash(wordmark), source_revision: lock.revision },
      { file: iconPath, sha256: hash(icon), source_revision: iconManifest.source_revision },
    ],
    treatment: "Original silver wordmark and existing Academy icon scaled proportionately with clear space on neutral dark native setup surfaces. Source vector paths, gradients, proportions and colours unchanged. Silver is used for the setup interface accent.",
    native_sizes: "Measured NSIS SegoeUI10 sidebar194x411 and visible header176x74 controls; BMP exports388x822 and352x148 are rendered at2x and must use AspectFitHeight. PNG helper wordmark300x72.",
    renderer: { sharp: sharp.versions.sharp, vips: sharp.versions.vips },
    files,
  };
  fs.writeFileSync(path.join(output, "setup-brand-manifest.json"), JSON.stringify(manifest, null, 2) + "\n");
  const preview = await sharp({ create: { width: 640, height: 450, channels: 3, background: "#f5f5f3" } }).composite([
    { input: await sharp(sidePng).resize(194, 411).png().toBuffer(), left: 18, top: 18 },
    { input: await sharp(headerPng).resize(176, 74).png().toBuffer(), left: 246, top: 22 },
    { input: await sharp({ create: { width: 320, height: 92, channels: 3, background: "#171a1d" } }).composite([{ input: helperPng, left: 10, top: 10 }]).png().toBuffer(), left: 246, top: 136 },
  ]).png().toBuffer();
  const cache = path.join(root, ".desktop-build");
  fs.mkdirSync(cache, { recursive: true });
  fs.writeFileSync(path.join(cache, "setup-brand-preview.png"), preview);
  console.log(JSON.stringify(manifest, null, 2));
}
main().catch((error) => { console.error(error.message); process.exitCode = 1; });
