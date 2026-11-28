// Builds the playable site into dist/: an installable web app that also plays offline.
//   node scripts/build.mjs
// index.html in the repo is the game itself (it also runs as a claude.ai artifact, which supplies the page
// skeleton). This script wraps it in a full page, points three.js at the copies in vendor/, adds the
// League config, a web app manifest and a service worker that caches the game for offline play.
import { cpSync, existsSync, mkdirSync, readdirSync, readFileSync, rmSync, statSync, writeFileSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { dirname, join, relative, sep } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = join(dirname(fileURLToPath(import.meta.url)), '..');
const out = join(root, 'dist');
const DATA = ['words.json', 'stage2.json', 'stage3.json', 'pictures.json'];
const FOLDERS = ['emoji', 'saymaz', 'icons', 'vendor', 'audio'];

for (const f of [...DATA, ...FOLDERS, 'index.html', 'config.js']) {
  if (!existsSync(join(root, f))) { console.error(`Missing ${f}: the build needs it.`); process.exit(1); }
}
rmSync(out, { recursive: true, force: true });
mkdirSync(out, { recursive: true });
for (const f of DATA) cpSync(join(root, f), join(out, f));
for (const d of FOLDERS) cpSync(join(root, d), join(out, d), { recursive: true });
cpSync(join(root, 'config.js'), join(out, 'config.js'));

// The page: the game's own markup and styles, inside a full document with the app's head tags.
let src = readFileSync(join(root, 'index.html'), 'utf8');
src = src.replaceAll('https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js', 'vendor/three.min.js');
src = src.replaceAll('https://cdn.jsdelivr.net/npm/three@0.128.0/examples/js/', 'vendor/ex/');
const head = `<!doctype html>
<html lang="en" translate="no" class="notranslate">
<head>
<meta charset="utf-8">
<meta name="google" content="notranslate">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="theme-color" content="#141a36">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-title" content="Mr. Saymaz">
<meta name="apple-mobile-web-app-status-bar-style" content="black-translucent">
<link rel="manifest" href="manifest.webmanifest">
<link rel="apple-touch-icon" href="icons/apple-touch-icon.png">
<link rel="icon" type="image/png" sizes="192x192" href="icons/icon-192.png">
<script src="config.js"></script>
<script>if ('serviceWorker' in navigator && (location.protocol === 'https:' || location.hostname === 'localhost')) addEventListener('load', () => navigator.serviceWorker.register('sw.js').catch(() => {}));</script>
<style>:root{color-scheme:light;padding-top:env(safe-area-inset-top,0px);padding-bottom:env(safe-area-inset-bottom,0px)}body{margin:0;font:14px system-ui,sans-serif}img{max-width:100%}[hidden]{display:none!important}</style>
`;
const cut = src.indexOf('</style>') + '</style>'.length;
if (cut < 8) { console.error('index.html: no <style> block found.'); process.exit(1); }
writeFileSync(join(out, 'index.html'), head + src.slice(0, cut) + '\n</head>\n<body translate="no" class="notranslate">\n' + src.slice(cut) + '\n</body>\n</html>\n');

writeFileSync(join(out, 'manifest.webmanifest'), JSON.stringify({
  name: 'Saving Mr. Saymaz', short_name: 'Mr. Saymaz', description: 'Match-3 English practice: save Mr. Saymaz!',
  start_url: './', scope: './', display: 'standalone', orientation: 'portrait',
  background_color: '#141a36', theme_color: '#141a36', lang: 'en',
  icons: [
    { src: 'icons/icon-192.png', sizes: '192x192', type: 'image/png' },
    { src: 'icons/icon-512.png', sizes: '512x512', type: 'image/png' },
    { src: 'icons/maskable-512.png', sizes: '512x512', type: 'image/png', purpose: 'maskable' }
  ]
}, null, 1));

// Every file in the site, in a fixed order. Their contents give the offline cache its version,
// so phones fetch a new copy exactly when something changed.
const walk = (d) => readdirSync(d).flatMap((f) => { const p = join(d, f); return statSync(p).isDirectory() ? walk(p) : [p]; });
const files = walk(out).map((p) => relative(out, p).split(sep).join('/')).sort();
const hash = createHash('sha1');
for (const f of files) hash.update(readFileSync(join(out, f)));
const version = hash.digest('hex').slice(0, 10);
const core = ['./', ...files.filter((f) => !f.startsWith('emoji/'))];
const pics = files.filter((f) => f.startsWith('emoji/'));
writeFileSync(join(out, 'sw.js'), `// Offline play: the game and its data are cached on the first visit; updates arrive when online.
const VERSION = '${version}';
const CORE = ${JSON.stringify(core)};
const PICS = ${JSON.stringify(pics)};
self.addEventListener('install', (e) => {
  e.waitUntil(caches.open('core-' + VERSION).then(c => c.addAll(CORE)).then(() =>
    caches.open('core-' + VERSION).then(c => Promise.all(PICS.map(u => c.add(u).catch(() => {}))))).then(() => self.skipWaiting()));
});
self.addEventListener('activate', (e) => {
  e.waitUntil(caches.keys().then(keys => Promise.all(keys.filter(k => k.startsWith('core-') && k !== 'core-' + VERSION).map(k => caches.delete(k)))).then(() => self.clients.claim()));
});
self.addEventListener('fetch', (e) => {
  const req = e.request; if (req.method !== 'GET') return;
  const url = new URL(req.url);
  // Google Fonts: keep a copy for offline.
  if (url.host === 'fonts.googleapis.com' || url.host === 'fonts.gstatic.com') {
    e.respondWith(caches.open('fonts').then(c => c.match(req).then(hit => hit || fetch(req).then(r => { c.put(req, r.clone()); return r; }))));
    return;
  }
  if (url.origin !== location.origin) return;
  // The page and config.js: fresh when online, cached when offline.
  if (req.mode === 'navigate' || url.pathname.endsWith('/config.js')) {
    e.respondWith(fetch(req).then(r => { const copy = r.clone(); caches.open('core-' + VERSION).then(c => c.put(req.mode === 'navigate' ? './' : req, copy)); return r; }).catch(() => caches.match(req.mode === 'navigate' ? './' : req, { ignoreSearch: true })));
    return;
  }
  e.respondWith(caches.match(req, { ignoreSearch: true }).then(hit => hit || fetch(req).then(r => {
    if (r.ok) { const copy = r.clone(); caches.open('core-' + VERSION).then(c => c.put(req, copy)); }
    return r;
  })));
});
`);
// The drag-and-drop zip carries the same headers in its own vercel.json, without the build step
// (an uploaded folder is already built; a Git deploy uses the repo's vercel.json).
const vc = JSON.parse(readFileSync(join(root, 'vercel.json'), 'utf8'));
writeFileSync(join(out, 'vercel.json'), JSON.stringify({ cleanUrls: vc.cleanUrls, headers: vc.headers }, null, 2) + '\n');
console.log(`Built dist/: ${files.length + 2} files, offline version ${version}.`);
