const assert = require('node:assert/strict');
const vm = require('node:vm');
const fs = require('node:fs');
const code = fs.readFileSync(__dirname + '/prisma.js', 'utf8');

function createSandbox(random) {
  let rafCb = null, keydownFn = null;
  const noop = () => {};
  const ctx = new Proxy({}, { get(_, p) {
    if (p === 'createLinearGradient') return () => ({ addColorStop: noop });
    if (p === 'canvas') return canvas;
    return noop;
  }});
  const canvas = { width: 800, height: 640, getContext: () => ctx, addEventListener: noop };
  const win = {};
  const doc = {
    getElementById: () => canvas,
    addEventListener: (ev, fn) => { if (ev === 'keydown') keydownFn = fn; }
  };
  const sandbox = {
    window: win, document: doc,
    requestAnimationFrame: cb => { rafCb = cb; },
    setTimeout: noop, clearTimeout: noop, setInterval: noop, clearInterval: noop,
    console, Math: Object.create(Math), performance: { now: () => 0 }
  };
  sandbox.Math.random = random;
  sandbox.globalThis = sandbox;
  vm.createContext(sandbox);
  vm.runInContext(code, sandbox);
  return {
    sandbox, win,
    pressKey: k => keydownFn && keydownFn({ key: k, preventDefault: noop }),
    tick: time => { const cb = rafCb; rafCb = null; if (cb) cb(time); }
  };
}

function startGame(random = () => 0) {
  const s = createSandbox(random);
  s.pressKey('Enter');
  return s;
}

const tests = [];
function test(name, fn) { tests.push({ name, fn }); }

test('state shape', () => {
  const s = startGame();
  const st = s.win.prisma.state();
  assert.equal(st.board.length, 14);
  st.board.forEach(r => assert.equal(r.length, 8));
  assert.ok(st.active && typeof st.active.x === 'number');
  assert.ok(Array.isArray(st.active.colors));
  assert.equal(st.active.colors.length, 3);
  st.active.colors.forEach(c => assert.ok(c >= 1 && c <= 4));
  assert.equal(typeof st.score, 'number');
  assert.equal(typeof st.paused, 'boolean');
  assert.equal(typeof st.over, 'boolean');
});

test('auto fall after 1000ms', () => {
  const s = startGame();
  const y0 = s.win.prisma.state().active.y;
  s.tick(1);
  s.tick(1001);
  assert.ok(s.win.prisma.state().active.y > y0, 'gem should fall');
});

test('bounds', () => {
  const s = startGame();
  for (let i = 0; i < 20; i++) s.win.prisma.move(-1);
  const st = s.win.prisma.state();
  assert.equal(st.active.x, 0);
  for (let i = 0; i < 20; i++) s.win.prisma.move(1);
  const st2 = s.win.prisma.state();
  assert.equal(st2.active.x, 7);
});

test('cycle', () => {
  let i = 0;
  const s = startGame(() => (i++ % 3) / 4);
  const c0 = s.win.prisma.state().active.colors.slice();
  s.win.prisma.cycle();
  const c1 = s.win.prisma.state().active.colors;
  assert.deepEqual(Array.from(c1), [c0[1], c0[2], c0[0]]);
});

test('pause', () => {
  const s = startGame();
  s.win.prisma.pause();
  assert.equal(s.win.prisma.state().paused, true);
  const y0 = s.win.prisma.state().active.y;
  s.tick(1);
  s.tick(1001);
  assert.equal(s.win.prisma.state().active.y, y0);
  s.win.prisma.pause();
  assert.equal(s.win.prisma.state().paused, false);
});

test('hard drop and clear 4+', () => {
  const s = startGame();
  const x = s.win.prisma.state().active.x;
  s.win.prisma.drop();
  const board = s.win.prisma.state().board;
  assert.equal(board.flat().filter(Boolean).length, 3);
  assert.ok(board.slice(-3).every(row => row[x] === 1));
  s.win.prisma.drop();
  assert.ok(s.win.prisma.state().score > 0);
  assert.ok(s.win.prisma.state().board.flat().every(value => value === 0));
});

test('game over', () => {
  let i = 0;
  const s = startGame(() => (i++ % 2) / 2);
  for (let j = 0; j < 5 && !s.win.prisma.state().over; j++) s.win.prisma.drop();
  assert.equal(s.win.prisma.state().over, true);
});

test('restart', () => {
  const s = startGame();
  s.win.prisma.restart();
  const st = s.win.prisma.state();
  assert.equal(st.score, 0);
  assert.equal(st.over, false);
});

(async () => {
  let pass = 0, fail = 0;
  for (const t of tests) {
    try { t.fn(); pass++; console.log(`PASS: ${t.name}`); }
    catch (e) { fail++; console.log(`FAIL: ${t.name} - ${e.message}`); }
  }
  console.log(`\nSummary: ${pass} passed, ${fail} failed, ${tests.length} total`);
  if (fail > 0) process.exitCode = 1;
})();
