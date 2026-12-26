import { contextBridge, ipcRenderer } from 'electron';

contextBridge.exposeInMainWorld('devdesktop', {
  startApi: () => ipcRenderer.invoke('start-api'),
  stopApi: () => ipcRenderer.invoke('stop-api'),
  getApiStatus: () => ipcRenderer.invoke('api-status'),
});