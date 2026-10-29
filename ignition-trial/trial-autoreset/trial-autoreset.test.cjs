const test = require('node:test');
const assert = require('node:assert/strict');
const { TWO_HOURS_MS, trialState, freshTrial, schedule, serviceExitListener } = require('./trial-autoreset.cjs');

test('recognizes an expired trial and validates an actual fresh two-hour timer', () => {
  assert.deepEqual(trialState('Trial Expired\n0:00:00\nReset Trial'), { expired: true, remainingSeconds: 0 });
  assert.equal(freshTrial(trialState('Trial Mode 1:59:58')), true);
  for (const text of ['Trial Mode 0:00:01', 'Trial Mode 1:00:00', 'Trial Mode 1:99:00', 'Page Not Found']) {
    assert.equal(freshTrial(trialState(text)), false);
  }
});

test('makes no browser calls between login/reset and each two-hour deadline', async () => {
  const login = 100000;
  let clock = login;
  const calls = [], waits = [];
  await schedule({
    now: () => clock,
    cycle: async () => {
      calls.push(clock);
      return calls.length === 1 ? { loginAt: clock, resetAt: null } : { loginAt: clock, resetAt: clock + 2000 };
    },
    waitUntil: async deadline => {
      waits.push(deadline);
      if (waits.length === 3) return false;
      clock = deadline;
      return true;
    }
  });
  assert.deepEqual(calls, [login, login + TWO_HOURS_MS, login + 2 * TWO_HOURS_MS + 2000]);
  assert.deepEqual(waits, [login + TWO_HOURS_MS, login + 2 * TWO_HOURS_MS + 2000, login + 3 * TWO_HOURS_MS + 4000]);
});

test('an initial expired-trial reset anchors the next attempt two hours later', async () => {
  const waits = [];
  await schedule({
    cycle: async () => ({ loginAt: 1000, resetAt: 8000 }),
    waitUntil: async deadline => { waits.push(deadline); return false; }
  });
  assert.deepEqual(waits, [8000 + TWO_HOURS_MS]);
});

test('service listener terminates when the original Gateway instance is absent', { skip: process.platform !== 'win32', timeout: 10000 }, async () => {
  let listener;
  try {
    const reason = await new Promise(resolve => { listener = serviceExitListener(2147483647, resolve); });
    assert.equal(reason, 'GATEWAY_STOPPED');
  } finally {
    if (listener && listener.exitCode === null) listener.kill();
  }
});

test('SCM listener remains subscribed to the real running Gateway without administrator access', {
  skip: process.platform !== 'win32' || !process.env.IGNITION_TEST_GATEWAY_PID, timeout: 10000
}, async () => {
  let reason = null;
  const listener = serviceExitListener(Number(process.env.IGNITION_TEST_GATEWAY_PID), value => { reason = value; });
  try {
    await new Promise(resolve => setTimeout(resolve, 2500));
    assert.equal(reason, null);
    assert.equal(listener.exitCode, null);
  } finally { listener.kill(); }
});
