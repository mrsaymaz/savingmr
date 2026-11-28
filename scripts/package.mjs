// Zips dist/ into release/saving-mr-saymaz-vercel.zip: drag its contents onto Vercel to publish
// without Git. Run `npm run package` (it builds first). Uses the system zip command.
import { execFileSync } from 'node:child_process';
import { existsSync, mkdirSync, rmSync, statSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = join(dirname(fileURLToPath(import.meta.url)), '..');
const dist = join(root, 'dist'), outDir = join(root, 'release'), zip = join(outDir, 'saving-mr-saymaz-vercel.zip');
if (!existsSync(join(dist, 'index.html'))) { console.error('Run the build first: node scripts/build.mjs'); process.exit(1); }
mkdirSync(outDir, { recursive: true }); rmSync(zip, { force: true });
execFileSync('zip', ['-q', '-r', '-9', zip, '.'], { cwd: dist, stdio: 'inherit' });
console.log(`Wrote release/saving-mr-saymaz-vercel.zip (${(statSync(zip).size / 1048576).toFixed(1)} MB).`);
