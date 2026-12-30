const { app, BrowserWindow, protocol, net, Menu } = require('electron'), path = require('path'), { pathToFileURL } = require('url');
app.commandLine.appendSwitch('force_high_performance_gpu'); app.commandLine.appendSwitch('ignore-gpu-blocklist'); app.commandLine.appendSwitch('autoplay-policy', 'no-user-gesture-required');
protocol.registerSchemesAsPrivileged([{ scheme: 'game', privileges: { standard: true, secure: true, supportFetchAPI: true } }]);
const root = path.join(__dirname, 'game');
app.whenReady().then(() => {
  protocol.handle('game', q => { const f = path.normalize(path.join(root, decodeURIComponent(new URL(q.url).pathname))); if (!f.startsWith(root + path.sep)) return new Response('', { status: 403 }); return net.fetch(pathToFileURL(f).toString()) });
  Menu.setApplicationMenu(null);
  const w = new BrowserWindow({ width: 1600, height: 900, fullscreen: true, backgroundColor: '#15171a', title: '南藝大嘉年華賽', webPreferences: { contextIsolation: true, nodeIntegration: false, sandbox: true } });
  w.webContents.setWindowOpenHandler(() => ({ action: 'deny' })); w.webContents.on('will-navigate', (e, u) => { if (!u.startsWith('game://')) e.preventDefault() });
  w.webContents.on('before-input-event', (e, i) => { if (i.type === 'keyDown' && i.key === 'F11') { w.setFullScreen(!w.isFullScreen()); e.preventDefault() } });
  w.loadURL('game://race/index.html');
});
app.on('window-all-closed', () => app.quit());
