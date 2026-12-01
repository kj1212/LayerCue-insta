// HTML 한 판을 ×2 PNG 로 — node shot.mjs <html> <selector> <out.png> [w h]
import puppeteer from 'puppeteer-core'; import path from 'node:path';
const [html, sel, out, w = 2560, h = 1440] = process.argv.slice(2);
const b = await puppeteer.launch({ executablePath: '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', headless: true, args: ['--allow-file-access-from-files'] });
const p = await b.newPage(); await p.setViewport({ width: +w, height: +h, deviceScaleFactor: 2 });
await p.goto('file://' + path.resolve(html)); await p.waitForFunction('window.__ok === true');
await (await p.$(sel)).screenshot({ path: out }); await b.close(); console.log('ok', out);
