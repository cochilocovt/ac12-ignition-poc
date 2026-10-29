'use strict';
const fs = require('node:fs');
const path = require('node:path');
const { spawn } = require('node:child_process');
const { setTimeout: sleep } = require('node:timers/promises');

const TWO_HOURS_MS = 2 * 60 * 60 * 1000;
const GATEWAY = 'http://localhost:8088';
const fail = code => Object.assign(new Error(code), { code });

function trialState(text) {
  if (/\bTrial\s+Expired\b/i.test(text)) return { expired: true, remainingSeconds: 0 };
  const m = text.match(/\bTrial\s+Mode\s+(\d+):(\d{2}):(\d{2})/i);
  if (!m || +m[2] > 59 || +m[3] > 59) return { expired: false, remainingSeconds: null };
  return { expired: false, remainingSeconds: +m[1] * 3600 + +m[2] * 60 + +m[3] };
}

function freshTrial(state) {
  return !state.expired && state.remainingSeconds >= 7140 && state.remainingSeconds <= 7200;
}

async function schedule({ cycle, waitUntil, now = Date.now, onWaiting = () => {} }) {
  let result = await cycle();
  let nextAt = (result.resetAt || result.loginAt) + TWO_HOURS_MS;
  for (;;) {
    onWaiting(nextAt);
    if (!await waitUntil(nextAt)) return;
    result = await cycle();
    nextAt = (result.resetAt || now()) + TWO_HOURS_MS;
  }
}

function serviceExitListener(gatewayPid, onStop) {
  if (!Number.isInteger(gatewayPid) || gatewayPid <= 0) throw fail('INVALID_GATEWAY_PID');
  // SCM event notifications work without a handle to the protected SYSTEM process.
  const listener = spawn('powershell.exe', ['-NoProfile', '-NonInteractive', '-File',
    path.join(__dirname, 'Wait-Gateway-Stop.ps1'), '-GatewayProcessId', String(gatewayPid)], {
    windowsHide: true, stdio: 'ignore'
  });
  listener.once('error', () => onStop('SERVICE_LISTENER_FAILED'));
  listener.once('exit', code => onStop(code === 0 ? 'GATEWAY_STOPPED' : 'SERVICE_LISTENER_FAILED'));
  return listener;
}

async function browserCycle({ chromium, credentials, stateDir, event, signal }) {
  if (signal.aborted) throw fail('STOPPED');
  const browser = await chromium.launch({ channel: 'chrome', headless: true });
  if (signal.aborted) { await browser.close(); throw fail('STOPPED'); }
  const cancelBrowser = () => { void browser.close().catch(() => {}); };
  signal.addEventListener('abort', cancelBrowser, { once: true });
  try {
    const page = await browser.newPage({ viewport: { width: 1100, height: 800 } });
    page.setDefaultTimeout(15000);
    // Credentials are sent only to this explicitly selected local Gateway.
    page.on('dialog', dialog => { void dialog.dismiss(); });
    await page.goto(GATEWAY + '/data/app/login', { waitUntil: 'domcontentloaded' });
    if (new URL(page.url()).origin !== GATEWAY) throw fail('UNEXPECTED_LOGIN_DESTINATION');
    const username = page.locator('input[name="username"]:visible');
    await username.fill(credentials.username);
    await username.press('Enter');
    const password = page.locator('input[name="password"]:visible');
    await password.fill(credentials.password);
    await password.press('Enter');
    try {
      await page.waitForURL(url => url.origin === GATEWAY && /^\/app(?:\/|$)/.test(url.pathname), { timeout: 20000 });
    } catch { throw fail('LOGIN_NEEDS_ATTENTION'); }
    const loginAt = Date.now();
    await page.goto(GATEWAY + '/app/platform/system/projects', { waitUntil: 'domcontentloaded' });
    await page.waitForFunction(() => /Trial\s+(?:Mode|Expired)/i.test(document.body.innerText), undefined, { timeout: 15000 });
    const bodyText = await page.locator('body').innerText();
    if (/\bMaker\s+Edition\b/i.test(bodyText) || /Ignition\s+Maker\b/i.test(bodyText)) throw fail('MAKER_EDITION_NOT_SUPPORTED');
    let state = trialState(bodyText);
    event('login_verified', { loginAt, remainingSeconds: state.remainingSeconds });
    if (!state.expired) {
      if (state.remainingSeconds === null) throw fail('TRIAL_STATE_UNKNOWN');
      return { loginAt, resetAt: null };
    }

    const stamp = new Date().toISOString().replace(/[:.]/g, '-');
    const snapshot = async label => {
      if (new URL(page.url()).pathname.startsWith('/app') &&
          await page.locator('input[type="password"]:visible').count() === 0) {
        await page.screenshot({ path: path.join(stateDir, stamp + '-' + label + '.png') });
      }
    };
    await snapshot('expired');
    const reset = page.getByRole('button', { name: 'Reset Trial', exact: true });
    await reset.waitFor({ state: 'visible' });
    event('reset_clicked', { clickedAt: Date.now() });
    await reset.click();
    const deadline = Date.now() + 20000;
    do {
      state = trialState(await page.locator('body').innerText());
      if (freshTrial(state)) {
        const resetAt = Date.now();
        await snapshot('reset-verified');
        event('reset_verified', { resetAt, remainingSeconds: state.remainingSeconds });
        return { loginAt, resetAt };
      }
      await sleep(500, undefined, { signal });
    } while (Date.now() < deadline);
    throw fail('RESET_NOT_VERIFIED');
  } finally {
    signal.removeEventListener('abort', cancelBrowser);
    await browser.close().catch(() => {});
  }
}

async function main(configPath) {
  const config = JSON.parse(fs.readFileSync(configPath, 'utf8').replace(/^\uFEFF/, ''));
  const { stateDir } = config;
  fs.mkdirSync(stateDir, { recursive: true });
  const lockPath = path.join(stateDir, 'worker.lock');
  const stopPath = path.join(stateDir, 'stop.signal');
  // Launcher checks existing ownership too; exclusive creation closes the race.
  const lock = fs.openSync(lockPath, 'wx');
  fs.writeFileSync(lock, String(process.pid));
  const controller = new AbortController();
  let stopReason = 'STOP_REQUESTED';
  let lastState = { pid: process.pid, gatewayPid: config.gatewayPid };
  const event = (phase, fields = {}) => {
    lastState = { ...lastState, phase, observedAt: new Date().toISOString(), ...fields };
    fs.writeFileSync(path.join(stateDir, 'status.json'), JSON.stringify(lastState, null, 2));
    fs.appendFileSync(path.join(stateDir, 'events.jsonl'), JSON.stringify({ phase, ...fields, at: lastState.observedAt }) + '\n');
  };
  const stop = reason => { stopReason = reason; controller.abort(); };
  let processListener, fileListener;
  try {
    const raw = JSON.parse(fs.readFileSync(config.credentialsFile, 'utf8').replace(/^\uFEFF/, ''));
    const credentials = raw.ignition.gateway_and_designer_administrator;
    if (typeof credentials.username !== 'string' || !credentials.username ||
        typeof credentials.password !== 'string' || !credentials.password) throw fail('CREDENTIALS_UNAVAILABLE');
    const { chromium } = require(path.join(config.nodeModules, 'playwright'));
    if (fs.existsSync(stopPath)) throw fail('STOP_SIGNAL_PRESENT');
    event('starting');
    processListener = serviceExitListener(config.gatewayPid, stop);
    fileListener = fs.watch(stateDir, (_, name) => {
      if (String(name) === 'stop.signal' && fs.existsSync(stopPath)) stop('STOP_REQUESTED');
    });
    process.once('SIGINT', () => stop('STOP_REQUESTED'));
    process.once('SIGTERM', () => stop('STOP_REQUESTED'));
    await schedule({
      cycle: () => browserCycle({ chromium, credentials, stateDir, event, signal: controller.signal }),
      waitUntil: async nextAt => {
        while (Date.now() < nextAt && !controller.signal.aborted) {
          try { await sleep(nextAt - Date.now(), undefined, { signal: controller.signal }); }
          catch (error) { if (error.name !== 'AbortError') throw error; }
        }
        return !controller.signal.aborted;
      },
      onWaiting: nextAt => event('waiting', { nextAt, nextRunAt: new Date(nextAt).toISOString(), browserOpen: false })
    });
    event('stopped', { reason: stopReason });
  } catch (error) {
    if (controller.signal.aborted) event('stopped', { reason: stopReason });
    else {
      // Never log Playwright exception messages, stacks, form values or auth URLs.
      event('needs_attention', { errorCode: /^[A-Z_]+$/.test(error.code || '') ? error.code : error.name });
      process.exitCode = 1;
    }
  } finally {
    fileListener?.close();
    if (processListener && processListener.exitCode === null) processListener.kill();
    fs.closeSync(lock);
    fs.unlinkSync(lockPath);
  }
}

module.exports = { TWO_HOURS_MS, trialState, freshTrial, schedule, serviceExitListener, browserCycle };
if (require.main === module) {
  main(process.argv[2]).catch(error => {
    console.error('Trial auto-reset stopped:', error.code === 'EEXIST' ? 'ALREADY_RUNNING' : 'STARTUP_FAILED');
    process.exitCode = 1;
  });
}
