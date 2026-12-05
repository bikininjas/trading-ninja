
import assert from 'node:assert/strict';
import { scryptSync } from 'node:crypto';
import { request } from 'node:http';
import { once } from 'node:events';
import { test } from 'node:test';

import { createDashboardServer, resolveHost } from '../server.js';

const PASSWORD = 'paper fixture password';
const SALT = Buffer.alloc(16, 1);
const HASH = ['scrypt', '16384', '8', '1', SALT.toString('base64'),
  scryptSync(PASSWORD, SALT, 32).toString('base64')].join('$');

async function app(t, readReport = () => ({ equity_eur: '9.37' })) {
  const { server } = createDashboardServer({
    poc: { passwordHash: HASH, readReport },
    fetchImpl: () => { throw new Error('appel API inattendu'); },
  });
  server.listen(0, '127.0.0.1');
  await once(server, 'listening');
  t.after(() => new Promise(resolve => server.close(resolve)));
  return `http://127.0.0.1:${server.address().port}`;
}

function login(url, password, origin = url, site = 'same-origin') {
  return fetch(url + '/login', {
    method: 'POST', redirect: 'manual', headers: { Origin: origin, 'Sec-Fetch-Site': site },
    body: new URLSearchParams({ password }),
  });
}

test('la connexion PAPER accepte le seul mot de passe et protège le rapport', async t => {
  const url = await app(t);
  const form = await (await fetch(url + '/login')).text();
  assert.match(form, /name="password"/);
  assert.doesNotMatch(form, /name="totp"/);
  assert.equal((await fetch(url + '/api/poc/report')).status, 401);

  const wrong = await login(url, 'incorrect');
  assert.equal(wrong.headers.get('location'), '/login?error=1');
  const response = await login(url, PASSWORD, 'null');
  assert.equal(response.headers.get('location'), '/');
  const cookie = response.headers.get('set-cookie').split(';')[0];
  assert.match(cookie, /^tn_poc_session=/);
  const headers = { Cookie: cookie };
  const page = await (await fetch(url, { headers })).text();
  assert.match(page, /Suivi Kraken/);
  const report = await fetch(url + '/api/poc/report', { headers });
  assert.equal(report.status, 200);
  assert.deepEqual(await report.json(), { equity_eur: '9.37' });
  assert.equal((await fetch(url + '/api/control/panic', { method: 'POST', headers })).status, 404);

  await fetch(url + '/logout', { method: 'POST', headers, redirect: 'manual' });
  assert.equal((await fetch(url + '/api/poc/report', { headers })).status, 401);
});

test('la vue PAPER refuse une liaison réseau ou une origine étrangère', async t => {
  assert.throws(() => resolveHost({ DASHBOARD_HOST: '0.0.0.0', DASHBOARD_ALLOW_REMOTE: 'true' }, true),
    /PAPER local/);
  assert.equal(resolveHost({ DASHBOARD_HOST: 'localhost' }, true), '127.0.0.1');
  const url = await app(t);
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

test('un journal indisponible renvoie une erreur sans exposer de détails internes', async t => {
  const url = await app(t, () => { throw new Error('private database path'); });
  const response = await login(url, PASSWORD);
  const cookie = response.headers.get('set-cookie').split(';')[0];
  const report = await fetch(url + '/api/poc/report', { headers: { Cookie: cookie } });
  assert.equal(report.status, 503);
  assert.deepEqual(await report.json(), { error: 'journal PAPER indisponible' });
});
