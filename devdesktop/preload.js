import { contextBridge, ipcRenderer } from 'electron';

contextBridge.exposeInMainWorld('devdesktop', {
  startApi: () => ipcRenderer.invoke('start-api'),
});