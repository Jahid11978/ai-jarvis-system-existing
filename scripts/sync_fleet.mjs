import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { dirname, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const source = resolve(root, 'registry', 'fleet.json');
const dest = resolve(root, 'web', 'src', 'fleet.json');

try {
  mkdirSync(dirname(dest), { recursive: true });
  writeFileSync(dest, readFileSync(source));
  console.log('synchronized web/src/fleet.json from fleet.json');
} catch (error) {
  console.error(`sync failed: ${error.message}`);
  process.exit(1);
}