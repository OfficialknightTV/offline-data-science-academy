/* Export the approved app icon into opaque iOS slots; frozen artwork is untouched. */
const fs = require('node:fs');
const path = require('node:path');
const crypto = require('node:crypto');
const sharp = require('sharp');
const root = path.resolve(__dirname, '..');
const assets = path.join(root, 'mobile', 'ios', 'Assets.xcassets');
const source = path.join(root, 'desktop', 'assets', 'mbani-academy.png');
const sourceHash = crypto.createHash('sha256').update(fs.readFileSync(source)).digest('hex');
if (sourceHash !== 'd7e88ac54611601f62f4ab6f2fd6119fb65161f0b83d2c2a472f005decfb896b') {
  throw new Error('The approved app icon changed. Review its provenance before export.');
}
const slots = [
  ['iphone',20,2],['iphone',20,3],['iphone',29,2],['iphone',29,3],
  ['iphone',40,2],['iphone',40,3],['iphone',60,2],['iphone',60,3],
  ['ipad',20,1],['ipad',20,2],['ipad',29,1],['ipad',29,2],
  ['ipad',40,1],['ipad',40,2],['ipad',76,1],['ipad',76,2],['ipad',83.5,2],
  ['ios-marketing',1024,1]
];
async function main() {
  const folder = path.join(assets, 'AppIcon.appiconset');
  fs.mkdirSync(folder, {recursive: true});
  const images = [];
  const sizes = [...new Set(slots.map(([,size,scale]) => size*scale))];
  const files = [];
  for (const pixels of sizes) {
    const filename = `mbani-${pixels}.png`;
    const buffer = await sharp(source).flatten({background:'#101215'})
      .resize(pixels,pixels).removeAlpha().png().toBuffer();
    fs.writeFileSync(path.join(folder, filename), buffer);
    files.push({filename, pixels, sha256:crypto.createHash('sha256').update(buffer).digest('hex')});
  }
  for (const [idiom,size,scale] of slots) images.push({idiom,size:`${size}x${size}`,scale:`${scale}x`,filename:`mbani-${size*scale}.png`});
  const writeJSON=(filename,value)=>fs.writeFileSync(filename,JSON.stringify(value,null,2)+'\n');
  writeJSON(path.join(folder,'Contents.json'),{images,info:{author:'MBANI',version:1}});
  writeJSON(path.join(assets,'Contents.json'),{info:{author:'MBANI',version:1}});
  const colors = path.join(assets,'LaunchBackground.colorset');
  fs.mkdirSync(colors,{recursive:true});
  writeJSON(path.join(colors,'Contents.json'),{colors:[{idiom:'universal',color:{'color-space':'srgb',components:{red:'0.063',green:'0.071',blue:'0.082',alpha:'1.000'}}}],info:{author:'MBANI',version:1}});
  writeJSON(path.join(root,'mobile','ios','icon-manifest.json'),{
    source:'desktop/assets/mbani-academy.png',source_sha256:sourceHash,
    frozen_symbol:'frontend/assets/mbani-icon.svg',
    frozen_symbol_sha256:'e6f49ac9f329fc8cb44db2bedb13510764f34f92ee8ac95104e9c5dc28a3dd38',
    treatment:'Approved silver symbol and proportions preserved; transparent outer corners flattened onto matching dark background for iOS. Platform applies the icon mask.',
    renderer:{sharp:sharp.versions.sharp,vips:sharp.versions.vips},files
  });
  console.log(`Exported ${files.length} opaque PNGs for ${images.length} iOS icon slots.`);
}
main().catch(error=>{console.error(error);process.exitCode=1;});
