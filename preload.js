/**
 * DataWhiz - Secure Preload Bridge
 * Exposes safe, whitelisted APIs to the renderer process via contextBridge.
 * Node integration is DISABLED in the renderer — all system access goes through here.
 */

const { contextBridge, ipcRenderer } = require('electron');

// Whitelist of IPC channels the renderer is allowed to invoke
const ALLOWED_INVOKE_CHANNELS = [
  'launch-dashboard',
  'show-save-dialog',
  'show-open-dialog',
  'get-app-version',
  'open-external-link',
];

// Whitelist of IPC channels the renderer is allowed to listen on
const ALLOWED_RECEIVE_CHANNELS = [
  'backend-status',
  'update-available',
  'download-progress',
];

contextBridge.exposeInMainWorld('electronAPI', {
  /**
   * Invoke an IPC channel and get a response from the main process.
   * Only whitelisted channels are permitted.
   */
  invoke: (channel, ...args) => {
    if (ALLOWED_INVOKE_CHANNELS.includes(channel)) {
      return ipcRenderer.invoke(channel, ...args);
    }
    console.warn(`[Preload] Blocked invoke on unauthorized channel: "${channel}"`);
    return Promise.reject(new Error(`Channel "${channel}" is not permitted.`));
  },

  /**
   * Listen for a one-time message from the main process.
   * Only whitelisted channels are permitted.
   */
  on: (channel, callback) => {
    if (ALLOWED_RECEIVE_CHANNELS.includes(channel)) {
      const subscription = (_event, ...args) => callback(...args);
      ipcRenderer.on(channel, subscription);
      // Return cleanup function
      return () => ipcRenderer.removeListener(channel, subscription);
    }
    console.warn(`[Preload] Blocked listener on unauthorized channel: "${channel}"`);
  },

  /**
   * Platform info (safe, read-only)
   */
  platform: process.platform,
});

console.log('[DataWhiz] Secure preload bridge initialized ✓');
