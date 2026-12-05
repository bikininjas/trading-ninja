
import assert from 'node:assert/strict';
import { scryptSync } from 'node:crypto';
import { once } from 'node:events';
import { request } from 'node:http';
import { test } from 'node:test';
import { createDashboardServer, resolveHost } from '../server.js';

const PASSWORD = 'local fixture password';
const SALT = Buffer.alloc(16, 1);
const HASH = ['scrypt', '16384', '8', '1', SALT.toString('base64'),
  scryptSync(PASSWORD, SALT, 32).toString('base64')].join('$');

async function app(t, extra = {}) {
  const calls = [];
  const { server } = createDashboardServer({
    desk: {
      passwordHash: HASH,
      command: async name => { calls.push(name); return { mode: 'LIVE', account: { eur_available: '9.37' } }; },
      fetchMarket: async url => new Response(JSON.stringify({
        error: [], result: url.pathname.endsWith('AssetPairs')
          ? { XXBTZEUR: { wsname: 'XBT/EUR', status: 'online', aclass_base: 'currency' } }
          : { XXBTZEUR: [[100, '2', '3', '1', '2.5', '2.25', '9', 10],
            [Math.floor(Date.now() / 1000), '3', '4', '2', '3', '3', '4', 15]] },
      })),
      ...extra,
    },
    fetchImpl: () => { throw new Error('appel API historique inattendu'); },
  });
  server.listen(0, '127.0.0.1');
  await once(server, 'listening');
  t.after(() => new Promise(resolve => server.close(resolve)));
  return { url: `http://127.0.0.1:${server.address().port}`, calls };
}

function login(url, password, origin = url, site = 'same-origin') {
  return fetch(url + '/login', {
    method: 'POST', redirect: 'manual', headers: { Origin: origin, 'Sec-Fetch-Site': site },
    body: new URLSearchParams({ password }),
  });
}

async function cookieFor(url) {
  const response = await login(url, PASSWORD, 'null');
  assert.equal(response.headers.get('location'), '/');
  return response.headers.get('set-cookie').split(';')[0];
}

test('la session Kraken locale lit le compte et masque les routes historiques', async t => {
  const { url } = await app(t);
  const form = await (await fetch(url + '/login')).text();
  assert.match(form, /name="password"/);
  assert.doesNotMatch(form, /name="totp"/);
  assert.equal((await fetch(url + '/api/kraken/status')).status, 401);
  assert.equal((await login(url, 'incorrect')).headers.get('location'), '/login?error=1');
  const cookie = await cookieFor(url);
  assert.match(cookie, /^tn_kraken_session=/);
  const headers = { Cookie: cookie };
  const page = await (await fetch(url, { headers })).text();
  assert.match(page, /Compte réel/);
  const response = await fetch(url + '/api/kraken/status', { headers });
  assert.equal((await response.json()).account.eur_available, '9.37');
  assert.equal((await fetch(url + '/api/control/panic', { method: 'POST', headers })).status, 404);
  await fetch(url + '/logout', { method: 'POST', headers, redirect: 'manual' });
  assert.equal((await fetch(url + '/api/kraken/status', { headers })).status, 401);
});

test('la vue Kraken refuse le réseau et une origine étrangère', async t => {
  assert.throws(() => resolveHost({ DASHBOARD_HOST: '0.0.0.0', DASHBOARD_ALLOW_REMOTE: 'true' }, true),
    /Kraken local/);
  assert.equal(resolveHost({ DASHBOARD_HOST: 'localhost' }, true), '127.0.0.1');
  const { url } = await app(t);
  assert.equal((await login(url, PASSWORD, 'http://example.test')).status, 403);
  assert.equal((await login(url, PASSWORD, 'null', 'cross-site')).status, 403);
  const status = await new Promise((resolve, reject) => {
    const req = request(url + '/login', { headers: { Host: 'example.test' } }, res => {
      res.resume();
      resolve(res.statusCode);
    });
    req.on('error', reject).end();
  });
  assert.equal(status, 403);
});

test('les graphiques utilisent les paires et bougies closes du catalogue Kraken', async t => {
  const { url } = await app(t);
  const headers = { Cookie: await cookieFor(url) };
  const markets = await fetch(url + '/api/kraken/markets', { headers });
  assert.deepEqual((await markets.json()).map(row => row.symbol), ['BTC/EUR']);
  const series = await fetch(url + '/api/kraken/candles?symbol=BTC%2FEUR&interval=240', { headers });
  assert.deepEqual((await series.json()).bars.map(bar => bar.close), ['2.5']);
  assert.equal((await fetch(url + '/api/kraken/candles?symbol=BTC%2FEUR&interval=5', { headers })).status, 400);
});

test('reprendre les achats exige le mot de passe et la confirmation du réel', async t => {
  const { url, calls } = await app(t);
  const headers = { Cookie: await cookieFor(url), Origin: url, 'Content-Type': 'application/json' };
  const post = data => fetch(url + '/api/kraken/action', { method: 'POST', headers, body: JSON.stringify(data) });
  assert.equal((await post({ action: 'resume', password: PASSWORD })).status, 403);
  assert.equal((await post({ action: 'start', password: 'bad', confirmation: 'KRAKEN REEL' })).status, 403);
  assert.deepEqual(calls, []);
  assert.equal((await post({ action: 'resume', password: PASSWORD, confirmation: 'KRAKEN REEL' })).status, 200);
  assert.equal((await post({ action: 'pause' })).status, 200);
  assert.deepEqual(calls, ['resume', 'pause']);
});
