// Copies game assets into the static build: catalog, arenas.json, all models, textures (HD remaster
// from assets/hd/ when HD_TEXTURES=1) and audio.
// Portraits are only copied when a catalog character references them.
//   node scripts/copy-assets.mjs <assetsDir> <outDir>
import fs from 'node:fs';
import path from 'node:path';

const [sourceArg, outputArg] = process.argv.slice(2);
if (!sourceArg || !outputArg) { console.error('usage: copy-assets.mjs <assetsDir> <outDir>'); process.exit(1); }
const src = fs.realpathSync(sourceArg);
const cat = JSON.parse(fs.readFileSync(path.join(src, 'catalog.json'), 'utf8'));
fs.mkdirSync(outputArg, { recursive: true });
const out = fs.realpathSync(outputArg);
if (src === out || src.startsWith(out + path.sep) || out.startsWith(src + path.sep)) {
  throw new Error('Source and output asset directories must be separate');
}
const assets = ['catalog.json', 'arenas.json', 'stages', 'models', 'textures', 'audio', 'ui', 'hud'];
const textureDiagnostics = new Set(['sheet.png', 'cluts.png', 'extra.bin']);
// A repeated standalone copy must also drop retired models, voice clips and portraits.
// Only replace managed paths inside a previous game build.
if (fs.existsSync(path.join(out, 'models/index.json'))) {
  for (const rel of [...assets, 'portraits']) fs.rmSync(path.join(out, rel), { recursive: true, force: true });
}
const cp = (rel) => {
  const a = path.join(src, rel);
  if (!fs.existsSync(a)) return;
  fs.mkdirSync(path.dirname(path.join(out, rel)), { recursive: true });
  // Dotfiles include the audio renderer's intermediate metadata and local OS files.
  fs.cpSync(a, path.join(out, rel), {
    recursive: true,
    filter(file) {
      const name = path.basename(file);
      return !name.startsWith('.') && !(rel === 'textures' && textureDiagnostics.has(name));
    },
  });
};
for (const f of assets) cp(f);
// The renderer only reads the frame and scrolling tables. Keep full decoder
// metadata beside the source images for extraction tools and parity tests.
const textureDir = path.join(out, 'textures');
if (fs.existsSync(textureDir)) {
  for (const entry of fs.readdirSync(textureDir, { withFileTypes: true })) {
    if (!entry.isDirectory()) continue;
    const file = path.join(textureDir, entry.name, 'meta.json');
    if (!fs.existsSync(file)) continue;
    const { texture_anims, texture_scrolls } = JSON.parse(fs.readFileSync(file, 'utf8'));
    fs.writeFileSync(file, JSON.stringify({ texture_anims, texture_scrolls }));
  }
}
let hd = 0;
const hdDir = path.join(src, 'hd');
if (process.env.HD_TEXTURES === '1' && fs.existsSync(hdDir)) {
  for (const entry of fs.readdirSync(hdDir, { withFileTypes: true })) {
    if (!entry.isDirectory()) continue;
    const set = entry.name;
    for (const f of fs.readdirSync(path.join(hdDir, set))) {
      if (!f.endsWith('.png')) continue;
      const dst = path.join(out, 'textures', set, f);
      if (!fs.existsSync(dst)) continue;
      fs.copyFileSync(path.join(hdDir, set, f), dst);
      hd++;
    }
  }
}
// The decoded models reference hundreds of small PNGs per arena. Embed their original
// bytes at publish time so a cold join downloads each model's textures in one request.
const modelDir = path.join(out, 'models');
if (fs.existsSync(modelDir)) {
  const files = fs.readdirSync(modelDir).filter(file => file.endsWith('.gltf'));
  for (const file of files) {
    const dest = path.join(modelDir, file);
    const model = JSON.parse(fs.readFileSync(dest, 'utf8'));
    let packed = false;
    for (const image of model.images ?? []) {
      if (!image.uri?.startsWith('../textures/') || !image.uri.endsWith('.png')) continue;
      const bytes = fs.readFileSync(path.resolve(modelDir, image.uri));
      // The stage animator needs the disc texture set after the PNG is embedded.
      image.extras = { ...image.extras, sourceUri: image.uri };
      image.uri = 'data:image/png;base64,' + bytes.toString('base64');
      packed = true;
    }
    if (packed) fs.writeFileSync(dest, JSON.stringify(model));
  }
  const ids = files.filter(file => /^\d{4}\.gltf$/.test(file)).map(file => Number.parseInt(file, 10)).sort((a, b) => a - b);
  fs.writeFileSync(path.join(modelDir, 'index.json'), JSON.stringify(ids));
}
for (const c of cat.characters ?? []) if (typeof c.portrait === 'string') cp(c.portrait);
console.log(`assets copied (${hd} HD textures)`);
