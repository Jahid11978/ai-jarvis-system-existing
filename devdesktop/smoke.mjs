import assert from 'node:assert/strict';
import { createDevServer } from './server.js';
import { startApi, stopApi, isApiUp, isApiManaged } from './api.js';

const preExisting = await isApiUp();
const api = await startApi();
if (!api.ok) {
  console.error(`SMOKE DESKTOP: FAIL — ${api.message}`);
  process.exit(1);
}
assert.equal(api.started, !preExisting);
assert.equal(isApiManaged(), api.started);

const { server, url } = await createDevServer({ port: 0 });

async function call(pathname, init) {
  const response = await fetch(`${url}${pathname}`, init);
  const text = await response.text();
  let body = text;
  try {
    body = JSON.parse(text);
  } catch {
    // Keep the HTML/text body for static checks.
  }
  return { status: response.status, body };
}

try {
  const index = await call('/');
  assert.equal(index.status, 200);
  assert.match(String(index.body), /DevTools/);

  const status = await call('/api/status');
  assert.equal(status.status, 200);
  assert.equal(status.body.counts.tools_ready, 28);

  const plan = await call('/api/plan', {
    method: 'POST',
    headers: { 'content-type': 'application/json' },
    body: JSON.stringify({ goal: 'check registry' }),
  });
  assert.equal(plan.status, 200);
  assert.equal(plan.body.steps.length, 3);

  const readOnly = await call('/api/run', {
    method: 'POST',
    headers: { 'content-type': 'application/json' },
    body: JSON.stringify({ goal: 'check registry', execute: true, yes: false }),
  });
  assert.equal(readOnly.status, 200);
  assert.equal(readOnly.body.run_status, 'executed');

  const blocked = await call('/api/run', {
    method: 'POST',
    headers: { 'content-type': 'application/json' },
    body: JSON.stringify({ goal: 'delete the activity log', execute: true, yes: true }),
  });
  assert.equal(blocked.status, 403);
  assert.equal(blocked.body.run_status, 'blocked');

  const origin = await call('/api/plan', {
    method: 'POST',
    headers: { 'content-type': 'application/json', origin: 'http://evil.example' },
    body: JSON.stringify({ goal: 'check registry' }),
  });
  assert.equal(origin.status, 200);

  console.log(
    'SMOKE DESKTOP: PASS (static UI, API proxy, read-only run, blocked consequential run, origin rewrite, API ownership/lifecycle)',
  );
} finally {
  await new Promise((resolve) => server.close(resolve));
  if (api.started) {
    const stopped = await stopApi();
    assert.equal(stopped.stopped, true);
    assert.equal(await isApiUp(), false);
  } else {
    assert.equal(await isApiUp(), true);
  }
}