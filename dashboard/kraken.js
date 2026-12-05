
import { execFile, spawn } from 'node:child_process';
import { randomUUID } from 'node:crypto';
import { once } from 'node:events';
import { open, rename, writeFile } from 'node:fs/promises';
import path from 'node:path';
import { promisify } from 'node:util';

const exec = promisify(execFile);
const API = 'https://api.kraken.com/0/public/';
const allowedIntervals = new Map([[60, 168], [240, 180], [1440, 120]]);
const symbolPattern = /^[A-Z0-9.]{1,20}\/EUR$/;
const EUR_EQUIVALENTS = new Set(['EURC', 'EURT', 'EURS', 'EURQ', 'EURCV', 'EUROP', 'EURI', 'AEUR']);
const TIMEOUT = 15_000;

export class DeskError extends Error {
  constructor(status, message) {
    super(message);
    this.status = status;
  }
}

export function createKrakenDesk({ backendDir, python, fetchMarket = fetch, command } = {}) {
  const interpreter = python || path.join(
    backendDir, '.venv', process.platform === 'win32' ? 'Scripts/python.exe' : 'bin/python',
  );
  const data = path.resolve(backendDir, '../data');
  const cli = command ?? (async name => {
    try {
      const { stdout } = await exec(interpreter, ['-X', 'utf8', '-m', 'app.kraken_desk', name], {
        cwd: backendDir, timeout: 40_000, maxBuffer: 512 * 1024, windowsHide: true,
      });
      return JSON.parse(stdout);
    } catch (error) {
      let message;
      try { message = JSON.parse(error.stderr).error; } catch { /* réponse incomplète */ }
      throw new DeskError(503, message ?? 'Le service Kraken est indisponible.');
    }
  });

  async function kraken(route, params = {}) {
    const url = new URL(route, API);
    for (const [key, value] of Object.entries(params)) url.searchParams.set(key, value);
    const response = await fetchMarket(url, { signal: AbortSignal.timeout(TIMEOUT) });
    if (!response.ok) throw new DeskError(503, 'Données publiques Kraken indisponibles.');
    const payload = await response.json();
    if (payload.error?.length || !payload.result) throw new DeskError(503, 'Kraken ne fournit pas ces données.');
    return payload.result;
  }

  let catalogue;
  let cataloguePromise;
  const candles = new Map();
  async function markets() {
    if (catalogue && catalogue.expires > Date.now()) return catalogue.rows;
    if (!cataloguePromise) {
      cataloguePromise = kraken('AssetPairs').then(raw => {
        const rows = new Map();
        for (const [id, info] of Object.entries(raw)) {
          const symbol = info.wsname?.replace(/^XBT\//, 'BTC/');
          if (!symbolPattern.test(symbol) || info.status !== 'online'
              || info.aclass_base !== 'currency' || EUR_EQUIVALENTS.has(symbol.split('/')[0])) continue;
          rows.set(symbol, { symbol, id, ordermin: info.ordermin, costmin: info.costmin });
        }
        catalogue = { rows, expires: Date.now() + 15 * 60_000 };
        return rows;
      }).finally(() => { cataloguePromise = undefined; });
    }
    return cataloguePromise;
  }

  let statusPromise;
  let starting = false;
  return {
    status() {
      if (!statusPromise) statusPromise = cli('status').finally(() => { statusPromise = undefined; });
      return statusPromise;
    },
    async markets() {
      return [...(await markets()).values()].sort((a, b) => a.symbol.localeCompare(b.symbol));
    },
    async candles(symbol, interval) {
      const limit = allowedIntervals.get(interval);
      const market = symbolPattern.test(symbol) && (await markets()).get(symbol);
      if (!market || !limit) throw new DeskError(400, 'Paire EUR ou période inconnue.');
      const key = `${symbol}:${interval}`;
      const cached = candles.get(key);
      if (cached?.expires > Date.now()) return cached.promise;
      const promise = kraken('OHLC', { pair: market.id, interval }).then(result => {
        const raw = Object.entries(result).find(([name]) => name !== 'last')?.[1];
        if (!Array.isArray(raw)) throw new DeskError(503, 'Historique Kraken indisponible.');
        const cutoff = Math.floor(Date.now() / 1000);
        const bars = raw.filter(row => row[0] + interval * 60 <= cutoff).slice(-limit)
          .map(([time, open, high, low, close, , volume]) => ({ time, open, high, low, close, volume }));
        return { symbol, interval, bars };
      }).catch(error => {
        candles.delete(key);
        throw error;
      });
      if (candles.size >= 100) candles.delete(candles.keys().next().value);
      candles.set(key, { expires: Date.now() + 60_000, promise });
      return promise;
    },
    async saveWatchlist(values) {
      if (!Array.isArray(values) || values.length < 1 || values.length > 24
          || values.some(value => typeof value !== 'string' || !symbolPattern.test(value))) {
        throw new DeskError(400, 'Choisissez entre une et 24 paires spot EUR.');
      }
      const list = [...new Set(values)];
      const available = await markets();
      if (list.some(symbol => !available.has(symbol))) throw new DeskError(400, 'Une paire n’est plus disponible.');
      const filename = path.join(data, 'kraken-live-watchlist.json');
      const pending = `${filename}.${randomUUID()}.tmp`;
      await writeFile(pending, JSON.stringify(list), { flag: 'wx' });
      await rename(pending, filename);
      return { watchlist: list };
    },
    async diversify() {
      const result = await cli('discover');
      if (!result.watchlist?.length) throw new DeskError(409, 'Aucune paire ne passe les filtres actuellement.');
      const available = await markets();
      const watchlist = result.watchlist.filter(symbol => available.has(symbol));
      if (!watchlist.length) throw new DeskError(409, 'Catalogue Kraken indisponible.');
      await this.saveWatchlist(watchlist);
      return { ...result, watchlist };
    },
    async action(action) {
      if (action !== 'start') {
        if (!['pause', 'resume', 'check'].includes(action)) throw new DeskError(400, 'Commande inconnue.');
        return cli(action);
      }
      if (starting) throw new DeskError(409, 'Démarrage en cours.');
      starting = true;
      try {
        await cli('check');
        const log = await open(path.join(data, 'kraken-live-engine.log'), 'a');
        try {
          const child = spawn(interpreter, ['-X', 'utf8', '-u', '-m', 'app.kraken_desk', 'serve'], {
            cwd: backendDir, detached: true, windowsHide: true,
            env: { ...process.env, I_UNDERSTAND_REAL_MONEY: 'true' },
            stdio: ['ignore', log.fd, log.fd],
          });
          await once(child, 'spawn');
          child.unref();
          return { starting: true, entries_enabled: false };
        } finally {
          await log.close();
        }
      } finally {
        starting = false;
      }
    },
  };
}
