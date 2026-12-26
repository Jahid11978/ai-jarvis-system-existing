import { app, BrowserWindow, ipcMain } from 'electron';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { createDevServer } from './server.js';
import { startApi, stopApi, isApiUp, isApiManaged } from './api.js';

const here = path.dirname(fileURLToPath(import.meta.url));
let mainWindow = null;
let devServer = null;

async function createWindow() {
  devServer = await createDevServer({ port: 0 });
  mainWindow = new BrowserWindow({
    width: 1280,
    height: 860,
    minWidth: 900,
    minHeight: 620,
    title: 'DevTools · jahid11978',
    webPreferences: {
      preload: path.join(here, 'preload.js'),
      contextIsolation: true,
      nodeIntegration: false,
    },
  });
  await mainWindow.loadURL(devServer.url);
  console.log(`DevTools window: ${devServer.url}`);

  const api = await startApi();
  console.log(`Local API: ${api.ok ? (api.started ? 'started' : 'already running') : api.message}`);
  if (!api.ok) console.warn(api.message);
  if (api.started) setTimeout(() => mainWindow?.reload(), 1200);
}

ipcMain.handle('start-api', () => startApi());
ipcMain.handle('stop-api', () => stopApi());
ipcMain.handle('api-status', async () => ({ ok: await isApiUp(), managed: isApiManaged() }));

app.whenReady().then(createWindow);

app.on('window-all-closed', () => {
  void stopApi();
  if (process.platform !== 'darwin') app.quit();
});

app.on('before-quit', () => {
  void stopApi();
});