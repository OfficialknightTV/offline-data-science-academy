/* Platform exports from the approved SVG; no font substitution or artwork edits. */
const fs = require('node:fs');
const path = require('node:path');
const crypto = require('node:crypto');
const sharp = require('sharp');
const root = path.resolve(__dirname, '..');
const source = path.join(root, 'frontend/assets/mbani-parent.svg');
const original = fs.readFileSync(source);
const digest = bytes => crypto.createHash('sha256').update(bytes).digest('hex');
const expected = '78b9d207ef1d5425bddf3ae41ac1c8d567c2b84827c9f9170d3e899a3e16879f';
if (digest(original) !== expected || digest(fs.readFileSync(path.join(root, 'brand/MBANI_PARENT_MASTER.svg'))) !== expected) {
  throw new Error('The approved MBANI wordmark source changed; export stopped.');
}
async function main() {
  const folder = path.join(root, 'mobile/ios/Assets.xcassets/MBANIWordmark.imageset');
  fs.mkdirSync(folder, {recursive:true});
  const images = [], files = [];
  for (const scale of [1,2,3]) {
    const filename = `mbani-wordmark-${scale}x.png`;
    // 196:33 exactly preserves the frozen SVG's 784:132 viewBox ratio.
    const bytes = await sharp(original).resize(196*scale,33*scale).png().toBuffer();
    fs.writeFileSync(path.join(folder, filename), bytes);
    images.push({idiom:'universal',scale:`${scale}x`,filename});
    files.push({filename,width:196*scale,height:33*scale,sha256:digest(bytes)});
  }
  fs.writeFileSync(path.join(folder,'Contents.json'), JSON.stringify({images,info:{author:'MBANI',version:1},properties:{'template-rendering-intent':'original'}},null,2)+'\n');
  fs.writeFileSync(path.join(root,'mobile/ios/wordmark-manifest.json'), JSON.stringify({
    source:'frontend/assets/mbani-parent.svg',source_sha256:expected,viewbox:{width:784,height:132},
    treatment:'Exact SVG artwork rasterized for iOS at its original aspect ratio; transparent background, original silver gradients, no recoloring or redrawing.',
    renderer:{sharp:sharp.versions.sharp,vips:sharp.versions.vips},files
  },null,2)+'\n');
  if (digest(fs.readFileSync(source)) !== expected) throw new Error('Source integrity check failed.');
  console.log('Exported the approved wordmark into three iOS scale slots.');
}
main().catch(error=>{console.error(error.message);process.exitCode=1;});
