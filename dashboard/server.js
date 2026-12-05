/**
 * Dashboard Trading Ninja — client mince de l'API d'administration.
 *
 * Rôle : servir une page de supervision et relayer les commandes vers FastAPI.
 * Le jeton JWT reste **dans ce processus** ; le navigateur ne reçoit qu'un cookie
 * de session HttpOnly, SameSite=Strict. Un XSS dans la page ne peut donc pas lire
 * le jeton qui permet de liquider un compte.
 *
 * Zéro dépendance : node:http, fetch natif, node:test. Node >= 20 suffit.
 *
 *     node server.js
 *     DASHBOARD_PORT=8081 API_BASE_URL=http://127.0.0.1:8080 node server.js
 *
 * Par défaut, écoute sur 127.0.0.1 uniquement. Une interface d'administration ne
 * se publie pas sur un réseau sans TLS ni reverse proxy.
 */

import http from 'node:http';
import { randomUUID } from 'node:crypto';
import { readFile } from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { createLocalAuth, isLocalRequest } from './local-auth.js';
import { createKrakenDesk, DeskError } from './kraken.js';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const PUBLIC_DIR = path.join(HERE, 'public');
const COOKIE_NAME = 'tn_session';
/* Sept jours : le cookie du navigateur et le jeton de l'API doivent rester alignés.
 * Le serveur prend le plus court des deux ; un cookie plus long qu'un jeton ne sert
 * à rien, un cookie plus court oblige à se reconnecter alors que le jeton vit encore. */
const SESSION_TTL_MS = 7 * 24 * 60 * 60 * 1000;
const MAX_BODY_BYTES = 8 * 1024;
/* Liste blanche : le dashboard ne relaie que les tables de supervision, jamais une
 * table arbitraire. L'API applique déjà sa propre liste, celle-ci évite même de
 * construire une URL inattendue à partir du navigateur. */
const HISTORY_TABLES = new Set(['llm_signals', 'risk_evaluations', 'positions', 'orders']);
const HISTORY_DEFAULT_LIMIT = 20;
const HISTORY_MAX_LIMIT = 50;

const TOTP_FIELD = '<label>Code Authy<input type="text" name="totp" inputmode="numeric" '
  + 'pattern="[0-9]{6}" maxlength="6" required autocomplete="one-time-code" placeholder="000000">'
  + '<small>Le code à six chiffres de votre application.</small></label>';

const PAGES = {
  '/': 'index.html',
  '/login': 'login.html',
};

const ASSETS = {
  '/app.js': ['app.js', 'text/javascript; charset=utf-8'],
  '/desk.js': ['desk.js', 'text/javascript; charset=utf-8'],
  '/desk.css': ['desk.css', 'text/css; charset=utf-8'],
  '/style.css': ['style.css', 'text/css; charset=utf-8'],
  '/favicon.svg': ['favicon.svg', 'image/svg+xml'],
  '/insights.js': ['insights.js', 'text/javascript; charset=utf-8'],
  '/market-intel.js': ['market-intel.js', 'text/javascript; charset=utf-8'],
  '/learning.js': ['learning.js', 'text/javascript; charset=utf-8'],
  '/supervision.js': ['supervision.js', 'text/javascript; charset=utf-8'],
  '/fonts/plex-sans-regular.woff2': ['fonts/plex-sans-regular.woff2', 'font/woff2'],
  '/fonts/plex-sans-medium.woff2': ['fonts/plex-sans-medium.woff2', 'font/woff2'],
};

const SECURITY_HEADERS = {
  'X-Content-Type-Options': 'nosniff',
  'X-Frame-Options': 'DENY',
  'Referrer-Policy': 'no-referrer',
  'Content-Security-Policy':
    "default-src 'self'; connect-src 'self'; img-src 'self' data:; " +
    "style-src 'self'; script-src 'self'; frame-ancestors 'none'",
};

function parseCookies(header = '') {
  return Object.fromEntries(
    header
      .split(';')
      .map((part) => part.trim())
      .filter((part) => part.includes('='))
      .map((part) => {
        const index = part.indexOf('=');
        return [part.slice(0, index), decodeURIComponent(part.slice(index + 1))];
      }),
  );
}

function sessionCookie(sessionId, ttlSeconds, secure, cookieName) {
  const parts = [
    `${cookieName}=${sessionId}`,
    'HttpOnly',
    'SameSite=Strict',
    'Path=/',
    `Max-Age=${ttlSeconds}`,
  ];
  if (secure) parts.push('Secure');
  return parts.join('; ');
}

function clearCookie(secure, cookieName) {
  return sessionCookie('', 0, secure, cookieName);
}

function securityHeaders(extra = {}) {
  return { ...SECURITY_HEADERS, 'Cache-Control': 'no-store', ...extra };
}

function sendJson(res, status, payload, headers = {}) {
  const body = JSON.stringify(payload ?? {});
  res.writeHead(status, securityHeaders({
    'Content-Type': 'application/json; charset=utf-8',
    ...headers,
  }));
  res.end(body);
}

function redirect(res, location, headers = {}) {
  res.writeHead(302, securityHeaders({ Location: location, ...headers }));
  res.end();
}

async function readBody(req, maxBytes = MAX_BODY_BYTES) {
  const chunks = [];
  let size = 0;
  for await (const chunk of req) {
    size += chunk.length;
    if (size > maxBytes) throw new Error('corps de requête trop volumineux');
    chunks.push(chunk);
  }
  return Buffer.concat(chunks).toString('utf8');
}

async function readJson(req, maxBytes = MAX_BODY_BYTES) {
  const raw = await readBody(req, maxBytes);
  if (!raw) return {};
  try {
    const value = JSON.parse(raw);
    return value && typeof value === 'object' ? value : {};
  } catch {
    return {};
  }
}

function sameOrigin(req) {
  const origin = req.headers.origin;
  if (!origin) return true; // curl, formulaires same-origin sans Origin
  try {
    return new URL(origin).host === req.headers.host;
  } catch {
    return false;
  }
}

function localFormOrigin(req) {
  // Referrer-Policy: no-referrer donne un Origin opaque au formulaire Chromium.
  return sameOrigin(req)
    || (req.headers.origin === 'null' && req.headers['sec-fetch-site'] === 'same-origin');
}

const LOOPBACK_HOSTS = new Set(['127.0.0.1', 'localhost', '::1']);

/**
 * Décide sur quelle interface écouter.
 *
 * Écouter ailleurs que sur la boucle expose une page d'administration au réseau :
 * le mot de passe et le code TOTP y circulent en clair si TLS n'est pas devant.
 * Comme pour le mode live, l'exposition demande deux gestes explicites.
 */
export function resolveHost(env = process.env, poc = false) {
  const host = env.DASHBOARD_HOST ?? '127.0.0.1';
  if (poc) {
    if (!['127.0.0.1', 'localhost'].includes(host)) {
      throw new Error('Le dashboard Kraken local exige DASHBOARD_HOST=127.0.0.1.');
    }
    return '127.0.0.1';
  }
  if (!LOOPBACK_HOSTS.has(host) && env.DASHBOARD_ALLOW_REMOTE !== 'true') {
    throw new Error(
      `DASHBOARD_HOST=${host} exposerait l'administration sur le réseau. `
      + 'Ajouter DASHBOARD_ALLOW_REMOTE=true dans dashboard/.env après avoir lu '
      + "dashboard/README.md : sans TLS, le mot de passe et le code Authy sont "
      + 'visibles sur le réseau.',
    );
  }
  return host;
}

export function createDashboardServer(options = {}) {
  const apiBaseUrl = (options.apiBaseUrl ?? process.env.API_BASE_URL ?? 'http://127.0.0.1:8080')
    .replace(/\/+$/, '');
  const sessionTtlMs = options.sessionTtlMs ?? SESSION_TTL_MS;
  const pollMs = options.pollMs ?? Number(process.env.DASHBOARD_POLL_MS ?? 2000);
  const cookieSecure = options.cookieSecure ?? process.env.DASHBOARD_COOKIE_SECURE === 'true';
  const fetchImpl = options.fetchImpl ?? fetch;
  const desk = options.desk ? createKrakenDesk({
    backendDir: path.resolve(HERE, '../backend'),
    python: process.env.DASHBOARD_POC_PYTHON,
    ...options.desk,
  }) : null;
  const localAuth = desk ? createLocalAuth(options.desk.passwordHash ?? process.env.DASHBOARD_POC_PASSWORD_HASH) : null;
  const cookieName = desk ? 'tn_kraken_session' : COOKIE_NAME;

  /** sid -> { token, expiresAt } */
  const sessions = new Map();

  function getSession(req) {
    const sid = parseCookies(req.headers.cookie ?? '')[cookieName];
    if (!sid) return null;
    const session = sessions.get(sid);
    if (!session) return null;
    if (session.expiresAt <= Date.now()) {
      sessions.delete(sid);
      return null;
    }
    return { sid, ...session };
  }

  function requireSession(req, res) {
    const session = getSession(req);
    if (!session) {
      sendJson(res, 401, { error: 'session requise' });
      return null;
    }
    return session;
  }

  async function callApi(pathname, { method = 'GET', token, body, timeout = 10_000 } = {}) {
    const headers = {};
    if (token) headers.Authorization = `Bearer ${token}`;
    if (body !== undefined) headers['Content-Type'] = 'application/json';
    try {
      const response = await fetchImpl(apiBaseUrl + pathname, {
        method,
        headers,
        body: body === undefined ? undefined : JSON.stringify(body),
        signal: AbortSignal.timeout(timeout),
      });
      const text = await response.text();
      let data = null;
      try {
        data = text ? JSON.parse(text) : null;
      } catch {
        data = { raw: text.slice(0, 500) };
      }
      return { status: response.status, data };
    } catch (error) {
      return { status: 502, data: { error: `API injoignable : ${error.message}` } };
    }
  }

  async function sendPage(res, filename) {
    let data = await readFile(path.join(PUBLIC_DIR, filename), 'utf8');
    if (filename === 'login.html') {
      data = data.replace('{{TOTP_FIELD}}', desk ? '' : TOTP_FIELD)
        .replace('{{LOGIN_ERROR}}', desk
          ? 'Vérifiez votre mot de passe ou réessayez dans quelques minutes.'
          : 'Identifiants refusés. Vérifiez le mot de passe et le code courant.')
        .replace('{{LOGIN_PROTECTION}}', desk ? 'Accès local par mot de passe' : 'Authentification à deux facteurs')
        .replace('{{LOGIN_DURATION}}', desk ? '12 heures' : '7 jours');
    }
    res.writeHead(200, securityHeaders({ 'Content-Type': 'text/html; charset=utf-8' }));
    res.end(data);
  }

  async function sendAsset(res, filename, contentType) {
    const data = await readFile(path.join(PUBLIC_DIR, filename));
    res.writeHead(200, securityHeaders({ 'Content-Type': contentType }));
    res.end(data);
  }

  function expireSession(res, session) {
    sessions.delete(session.sid);
    sendJson(res, 401, { error: 'session expirée' }, { 'Set-Cookie': clearCookie(cookieSecure, cookieName) });
  }

  async function handle(req, res) {
    if (desk && !isLocalRequest(req)) return sendJson(res, 403, { error: 'accès local uniquement' });
    const url = new URL(req.url ?? '/', `http://${req.headers.host ?? 'localhost'}`);
    const pathname = url.pathname;
    const method = req.method ?? 'GET';

    if (method === 'GET' && Object.hasOwn(PAGES, pathname)) {
      const session = getSession(req);
      if (pathname === '/login') {
        if (session) return redirect(res, '/');
        return sendPage(res, PAGES[pathname]);
      }
      if (!session) return redirect(res, '/login');
      return sendPage(res, desk ? 'desk.html' : PAGES[pathname]);
    }

    if (method === 'GET' && Object.hasOwn(ASSETS, pathname)) {
      const [filename, contentType] = ASSETS[pathname];
      return sendAsset(res, filename, contentType);
    }

    if (method === 'POST' && pathname === '/login') {
      if (desk && !localFormOrigin(req)) {
        return sendJson(res, 403, { error: 'origine refusée' });
      }
      const form = new URLSearchParams(await readBody(req));
      const password = form.get('password') ?? '';
      const totp = (form.get('totp') ?? '').replace(/\s+/g, '');
      if (!password || (!desk && !/^\d{6}$/.test(totp))) {
        return redirect(res, '/login?error=1');
      }
      const result = desk
        ? await localAuth.login(password)
        : await callApi('/api/auth/login', { method: 'POST', body: { password, totp } });
      if (result.status !== 200 || (!desk && !result.data?.token)) {
        return redirect(res, '/login?error=1');
      }
      const sid = randomUUID();
      // Purge les sessions expirées : sans cela, un serveur qui tourne des jours
      // accumule une entrée par connexion, y compris celles jamais relues.
      const now = Date.now();
      for (const [key, value] of sessions) {
        if (value.expiresAt <= now) sessions.delete(key);
      }
      const apiTtlMs = Number(result.data.expires_in) > 0
        ? Number(result.data.expires_in) * 1000
        : sessionTtlMs;
      const ttlMs = Math.min(sessionTtlMs, apiTtlMs);
      sessions.set(sid, { token: result.data.token, expiresAt: now + ttlMs });
      return redirect(res, '/', {
        'Set-Cookie': sessionCookie(sid, Math.floor(ttlMs / 1000), cookieSecure, cookieName),
      });
    }

    if (method === 'POST' && pathname === '/logout') {
      if (!(desk ? localFormOrigin(req) : sameOrigin(req))) {
        return sendJson(res, 403, { error: 'origine refusée' });
      }
      const session = getSession(req);
      if (session) sessions.delete(session.sid);
      return redirect(res, '/login', { 'Set-Cookie': clearCookie(cookieSecure, cookieName) });
    }

    if (desk) {
      if (!pathname.startsWith('/api/kraken/')) return sendJson(res, 404, { error: 'introuvable' });
      if (!requireSession(req, res)) return;
      if (method === 'POST' && !localFormOrigin(req)) {
        return sendJson(res, 403, { error: 'origine refusée' });
      }
      try {
        if (method === 'GET') {
          if (pathname === '/api/kraken/status') return sendJson(res, 200, await desk.status());
          if (pathname === '/api/kraken/markets') return sendJson(res, 200, await desk.markets());
          if (pathname === '/api/kraken/candles') {
            return sendJson(res, 200, await desk.candles(
              url.searchParams.get('symbol') ?? '', Number(url.searchParams.get('interval')),
            ));
          }
        }
        if (method === 'POST' && pathname === '/api/kraken/diversify') {
          return sendJson(res, 200, await desk.diversify());
        }
        if (method === 'POST' && pathname === '/api/kraken/watchlist') {
          return sendJson(res, 200, await desk.saveWatchlist((await readJson(req)).symbols));
        }
        if (method === 'POST' && pathname === '/api/kraken/action') {
          const { action, password, confirmation } = await readJson(req);
          if (!['start', 'resume', 'pause', 'check'].includes(action)) {
            return sendJson(res, 400, { error: 'Commande inconnue' });
          }
          if (action === 'start' || action === 'resume') {
            if (confirmation !== 'KRAKEN REEL' || typeof password !== 'string'
                || (await localAuth.login(password)).status !== 200) {
              return sendJson(res, 403, { error: 'Mot de passe ou confirmation du réel incorrect' });
            }
          }
          return sendJson(res, 200, await desk.action(action));
        }
      } catch (error) {
        return sendJson(res, error instanceof DeskError ? error.status : 503, {
          error: error instanceof DeskError ? error.message : 'Service Kraken indisponible.',
        });
      }
      return sendJson(res, 404, { error: 'introuvable' });
    }

    if (method === 'GET' && pathname === '/api/status') {
      const session = requireSession(req, res);
      if (!session) return;
      const result = await callApi('/api/status', { token: session.token });
      if (result.status === 401) return expireSession(res, session);
      return sendJson(res, result.status, result.data);
    }

    if (method === 'GET' && pathname === '/api/stats') {
      const session = requireSession(req, res);
      if (!session) return;
      const result = await callApi('/api/stats', { token: session.token });
      if (result.status === 401) return expireSession(res, session);
      return sendJson(res, result.status, result.data);
    }

    if (method === 'GET' && pathname === '/api/settings') {
      const session = requireSession(req, res);
      if (!session) return;
      const result = await callApi('/api/settings', { token: session.token });
      if (result.status === 401) return expireSession(res, session);
      return sendJson(res, result.status, result.data);
    }

    const idPart = '[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}';
    const insightGet = new Set(['/api/system/health', '/api/insights/overview', '/api/insights/cycles',
      '/api/insights/experiments', '/api/insights/confidence', '/api/insights/protection',
      '/api/insights/policy', '/api/insights/learning', '/api/insights/market-intel', '/api/insights/feasibility', '/api/diagnostics/opportunities']);
    const insightPost = new Set(['/api/control/entries', '/api/settings/preview',
      '/api/insights/replay', '/api/insights/experiments']);
    const insightRead = method === 'GET' && (insightGet.has(pathname)
      || new RegExp(`^/api/insights/cycles/${idPart}(?:/events)?$`, 'i').test(pathname)
      || new RegExp(`^/api/positions/${idPart}/diagnostics$`, 'i').test(pathname));
    const insightWrite = method === 'POST' && (insightPost.has(pathname)
      || new RegExp(`^/api/insights/cycles/${idPart}/replay$`, 'i').test(pathname)
      || new RegExp(`^/api/insights/incidents/${idPart}/acknowledge$`, 'i').test(pathname)
      || new RegExp(`^/api/control/positions/${idPart}/adopt-policy$`, 'i').test(pathname));
    if (insightRead || insightWrite) {
      if (insightWrite && !sameOrigin(req)) return sendJson(res, 403, { error: 'origine refusée' });
      const session = requireSession(req, res);
      if (!session) return;
      const body = insightWrite ? await readJson(req, 8 * 1024 * 1024) : undefined;
      const result = await callApi(pathname + url.search, { method, token: session.token, body,
        timeout: pathname === '/api/insights/feasibility' ? 20_000 : 10_000 });
      if (result.status === 401) return expireSession(res, session);
      return sendJson(res, result.status, result.data);
    }

    if (method === 'GET' && pathname.startsWith('/api/history/')) {
      const session = requireSession(req, res);
      if (!session) return;
      const match = /^\/api\/history\/([a-z_]+)$/.exec(pathname);
      const table = match?.[1];
      if (!table || !HISTORY_TABLES.has(table)) {
        return sendJson(res, 400, { error: 'table non exposée' });
      }
      const requested = Number.parseInt(url.searchParams.get('limit') ?? '', 10);
      const limit = Number.isFinite(requested)
        ? Math.min(HISTORY_MAX_LIMIT, Math.max(1, requested))
        : HISTORY_DEFAULT_LIMIT;
      const result = await callApi(
        `/api/history/${table}?limit=${limit}`,
        { token: session.token },
      );
      if (result.status === 401) return expireSession(res, session);
      return sendJson(res, result.status, result.data);
    }

    if (method === 'POST' && pathname === '/api/settings') {
      if (!sameOrigin(req)) return sendJson(res, 403, { error: 'origine refusée' });
      const session = requireSession(req, res);
      if (!session) return;
      const body = await readJson(req);
      const result = await callApi('/api/settings', {
        method: 'POST', token: session.token, body,
      });
      if (result.status === 401) return expireSession(res, session);
      return sendJson(res, result.status, result.data);
    }

    if (method === 'POST' && pathname.startsWith('/api/control/')) {
      if (!sameOrigin(req)) return sendJson(res, 403, { error: 'origine refusée' });
      const session = requireSession(req, res);
      if (!session) return;

      const allowed = new Set(['/api/control/pause', '/api/control/resume', '/api/control/panic',
        '/api/control/paper-balance',
        '/api/control/kill-switch', '/api/control/circuit-breaker/reset', '/api/control/reconcile']);
      if (!allowed.has(pathname)) return sendJson(res, 404, { error: 'commande non exposée' });
      let body;
      if (new Set(['/api/control/panic', '/api/control/kill-switch', '/api/control/circuit-breaker/reset',
        '/api/control/paper-balance']).has(pathname)) {
        const payload = await readJson(req);
        if (pathname === '/api/control/paper-balance') {
          body = { balance: payload.balance };
        } else {
        const totp = String(payload.totp ?? '').replace(/\s+/g, '');
        if (!/^\d{6}$/.test(totp)) {
          return sendJson(res, 400, { error: 'code TOTP à 6 chiffres requis' });
        }
        body = { totp };
        }
      }
      const result = await callApi(pathname, { method: 'POST', token: session.token, body });
      if (result.status === 401) return expireSession(res, session);
      return sendJson(res, result.status, result.data);
    }

    if (method === 'GET' && pathname === '/events') {
      const session = requireSession(req, res);
      if (!session) return;
      res.writeHead(200, securityHeaders({
        'Content-Type': 'text/event-stream; charset=utf-8',
        'Cache-Control': 'no-cache, no-transform',
        Connection: 'keep-alive',
        'X-Accel-Buffering': 'no',
      }));
      res.write('retry: 3000\n\n');

      let closed = false;
      let polling = false;
      let timer = null;
      const stop = () => {
        closed = true;
        if (timer) clearInterval(timer);
      };
      req.on('close', stop);

      const tick = async () => {
        if (closed || polling) return;
        polling = true;
        let result;
        try {
          result = await callApi('/api/status', { token: session.token });
        } finally {
          polling = false;
        }
        if (closed) return;
        if (result.status === 401) {
          sessions.delete(session.sid);
          res.write('event: expired\ndata: {}\n\n');
          stop();
          res.end();
          return;
        }
        try {
          res.write(`data: ${JSON.stringify(result.data)}\n\n`);
        } catch {
          stop();
        }
      };

      await tick();
      if (!closed) timer = setInterval(tick, pollMs);
      return;
    }

    return sendJson(res, 404, { error: 'introuvable' });
  }

  const server = http.createServer((req, res) => {
    handle(req, res).catch((error) => {
      if (!res.headersSent) {
        sendJson(res, 500, { error: `erreur interne : ${error.message}` });
      } else {
        res.end();
      }
    });
  });

  return { server, sessions, config: { apiBaseUrl, sessionTtlMs, pollMs, cookieSecure } };
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const real = process.argv.includes('--kraken');
  try {
    process.loadEnvFile(path.join(HERE, real ? '.env.poc' : '.env'));
  } catch {
    // Les variables d'environnement suffisent si le fichier local est absent.
  }

  let host;
  let dashboard;
  try {
    host = resolveHost(process.env, real);
    dashboard = createDashboardServer(real ? { desk: {} } : {});
  } catch (error) {
    console.error(error.message);
    process.exit(1);
  }

  const port = Number(process.env.DASHBOARD_PORT ?? 8081);
  const { server, config } = dashboard;
  server.listen(port, host, () => {
    console.log(`Dashboard Trading Ninja : http://${host}:${port}`);
    console.log(real ? 'Compte Kraken spot et journal LIVE' : `API : ${config.apiBaseUrl}`);
    if (!LOOPBACK_HOSTS.has(host)) {
      console.warn(
        '\nATTENTION : dashboard exposé au réseau sans TLS.\n'
        + '  Le mot de passe et le code Authy circulent en clair.\n'
        + '  Utiliser Tailscale/WireGuard ou un reverse proxy HTTPS.\n'
        + '  Ne jamais ouvrir ce port directement sur Internet.\n',
      );
    }
  });
}
