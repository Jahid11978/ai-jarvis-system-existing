import { existsSync } from 'node:fs';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import path from 'node:path';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const web = path.join(root, 'web');
const npm = process.platform === 'win32' ? 'npm.cmd' : 'npm';
const useShell = process.platform === 'win32';

const depsReady = () => {
  const bin = path.join(web, 'node_modules', '.bin');
  const tsc = process.platform === 'win32' ? 'tsc.cmd' : 'tsc';
  return existsSync(path.join(bin, tsc));
};

const action = process.argv[2] || 'build';

if (action === 'install' || !depsReady()) {
  const install = spawnSync(
    npm,
    ['--prefix', 'web', 'ci', '--no-audit', '--no-fund'],
    { stdio: 'inherit', shell: useShell },
  );
  if (install.error) {
    console.error(install.error.message);
    process.exit(1);
  }
  if (install.status !== 0) process.exit(install.status ?? 1);
  if (action === 'install') process.exit(0);
}

const run = spawnSync(npm, ['--prefix', 'web', 'run', action], {
  stdio: 'inherit',
  shell: useShell,
});
if (run.error) {
  console.error(run.error.message);
  process.exit(1);
}
process.exit(run.status ?? 1);