import { spawn } from 'node:child_process';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(here, '..');
const STATUS_URL = 'http://127.0.0.1:8765/status';

let startedChild = null;

async function isApiUp() {
  try {
    const response = await fetch(STATUS_URL, { signal: AbortSignal.timeout(1500) });
    return response.ok;
  } catch {
    return false;
  }
}

export async function startApi() {
  if (await isApiUp()) return { ok: true, started: false, message: 'API already running' };
  if (startedChild) await stopApi();

  const python = process.platform === 'win32' ? 'python' : 'python3';
  const child = spawn(python, ['ai-jarvis.py', 'serve'], {
    cwd: ROOT,
    stdio: ['ignore', 'pipe', 'pipe'],
  });
  child.stdout.on('data', (chunk) => process.stdout.write(`[api] ${chunk}`));
  child.stderr.on('data', (chunk) => process.stderr.write(`[api] ${chunk}`));
  child.on('error', (error) => process.stderr.write(`[api] spawn error: ${error.message}\n`));
  startedChild = child;

  for (let attempt = 0; attempt < 40; attempt += 1) {
    await new Promise((resolve) => setTimeout(resolve, 250));
    if (await isApiUp()) return { ok: true, started: true, message: 'API started' };
  }

  child.kill();
  startedChild = null;
  return { ok: false, started: false, message: 'API did not start; check Python and the system package' };
}

export async function stopApi() {
  if (!startedChild) {
    return { ok: true, stopped: false, message: 'API was not started by this desktop' };
  }

  const child = startedChild;
  startedChild = null;
  await new Promise((resolve) => {
    const timer = setTimeout(resolve, 2000);
    child.once('exit', () => {
      clearTimeout(timer);
      resolve();
    });
    child.kill();
    setTimeout(() => {
      clearTimeout(timer);
      resolve();
    }, 2000);
  });

  return { ok: true, stopped: true, message: 'API stopped' };
}

export function isApiManaged() {
  return startedChild !== null;
}

export { isApiUp };