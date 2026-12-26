import { createServer } from 'node:http';
import { readFile } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const here = path.dirname(fileURLToPath(import.meta.url));
const DEFAULT_DIST = path.resolve(here, '..', 'devtools', 'dist');
const DEFAULT_API = 'http://127.0.0.1:8765';

const MIME = {
  '.html': 'text/html; charset=utf-8',
  '.js': 'text/javascript; charset=utf-8',
  '.css': 'text/css; charset=utf-8',
  '.json': 'application/json; charset=utf-8',
  '.svg': 'image/svg+xml',
  '.png': 'image/png',
  '.ico': 'image/x-icon',
  '.woff': 'font/woff',
  '.woff2': 'font/woff2',
};

export async function createDevServer({ dist = DEFAULT_DIST, apiTarget = DEFAULT_API, port = 5175 } = {}) {
  const api = new URL(apiTarget);

  const server = createServer(async (req, res) => {
    try {
      if (req.url?.startsWith('/api')) {
        const chunks = [];
        for await (const chunk of req) chunks.push(chunk);
        const body = chunks.length ? Buffer.concat(chunks) : undefined;

        const headers = { accept: req.headers.accept ?? 'application/json' };
        if (req.headers['content-type']) headers['content-type'] = req.headers['content-type'];
        if (body) headers['content-length'] = String(body.length);
        // The upstream API checks Host/Origin. The local desktop origin is not
        // an allowed API origin, so the proxy rewrites those two headers.
        headers.host = `${api.hostname}:${api.port}`;

        const target = new URL(req.url, api);
        target.pathname = target.pathname.replace(/^\/api/, '');
        const upstream = await fetch(target, {
          method: req.method,
          headers,
          body: req.method === 'GET' || req.method === 'HEAD' ? undefined : body,
        });
        const buf = Buffer.from(await upstream.arrayBuffer());
        const outHeaders = { ...upstream.headers };
        outHeaders['content-length'] = String(buf.length);
        delete outHeaders['transfer-encoding'];
        delete outHeaders['content-encoding'];
        delete outHeaders['connection'];
        res.writeHead(upstream.status, outHeaders);
        res.end(buf);
        return;
      }

      const pathname = decodeURIComponent((req.url || '/').split('?')[0]);
      const relative = pathname === '/' ? '/index.html' : pathname;
      const file = path.resolve(dist, `.${pathname}`);
      if (file !== dist && !file.startsWith(dist + path.sep)) {
        res.writeHead(403, { 'content-type': 'text/plain; charset=utf-8' });
        res.end('forbidden');
        return;
      }

      try {
        const data = await readFile(file);
        res.writeHead(200, {
          'content-type': MIME[path.extname(file)] ?? 'application/octet-stream',
          'cache-control': 'no-cache',
        });
        res.end(data);
      } catch {
        const index = await readFile(path.join(dist, 'index.html'));
        res.writeHead(200, { 'content-type': 'text/html; charset=utf-8', 'cache-control': 'no-cache' });
        res.end(index);
      }
    } catch (error) {
      res.writeHead(500, { 'content-type': 'application/json; charset=utf-8' });
      res.end(JSON.stringify({ error: 'desktop server error', message: String(error) }));
    }
  });

  await new Promise((resolveListen) => server.listen(port, '127.0.0.1', resolveListen));
  const address = server.address();
  const actualPort = typeof address === 'object' && address ? address.port : port;
  return { server, port: actualPort, url: `http://127.0.0.1:${actualPort}` };
}

const isDirect = process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url);
if (isDirect) {
  const { url } = await createDevServer({ port: Number(process.env.PORT || 5175) });
  console.log(`DevTools desktop server: ${url} (api ${DEFAULT_API})`);
}