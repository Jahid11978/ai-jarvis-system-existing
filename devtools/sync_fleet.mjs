import { readFile, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const source = path.join(here, '..', 'web', 'src', 'fleet.json');
const target = path.join(here, 'src', 'fleet.json');

const text = await readFile(source, 'utf8');
JSON.parse(text);
await writeFile(target, text);
console.log(`synced fleet: ${source} -> ${target}`);