
import { execFile } from 'node:child_process';
import { scrypt as deriveKey, timingSafeEqual } from 'node:crypto';
import path from 'node:path';
import { promisify } from 'node:util';

const exec = promisify(execFile);
const scrypt = promisify(deriveKey);

export function createPoc({ passwordHash, backendDir, python, readReport }) {
  const match = /^scrypt\$16384\$8\$1\$([A-Za-z0-9+/]+={0,2})\$([A-Za-z0-9+/]+={0,2})$/.exec(passwordHash ?? '');
  const salt = match && Buffer.from(match[1], 'base64');
  const expected = match && Buffer.from(match[2], 'base64');
  if (salt?.length !== 16 || expected?.length !== 32) {
    throw new Error('DASHBOARD_POC_PASSWORD_HASH doit être un hash créé par backend/scripts/hash_password.py');
  }

  const interpreter = python || path.join(
    backendDir, '.venv', process.platform === 'win32' ? 'Scripts/python.exe' : 'bin/python',
  );
  const read = readReport ?? (async () => {
    const { stdout } = await exec(interpreter, ['-X', 'utf8', '-m', 'app.poc', 'report'], {
      cwd: backendDir,
      timeout: 8000,
      maxBuffer: 256 * 1024,
      windowsHide: true,
    });
    return JSON.parse(stdout);
  });

  // Instance sur la boucle locale, avec un budget commun de tentatives.
  let attempts = [];
  let inFlight;
  return {
    async login(password) {
      const now = Date.now();
      attempts = attempts.filter(time => now - time < 5 * 60_000);
      if (attempts.length >= 5) return { status: 429 };
      attempts.push(now);
      const actual = await scrypt(password, salt, expected.length, { N: 16384, r: 8, p: 1 });
      if (!timingSafeEqual(actual, expected)) return { status: 401 };
      attempts = [];
      return { status: 200, data: { expires_in: 12 * 60 * 60 } };
    },
    report() {
      if (!inFlight) inFlight = Promise.resolve().then(read).finally(() => { inFlight = undefined; });
      return inFlight;
    },
  };
}

export function isLocalRequest(req) {
  const port = req.socket.localPort;
  const hosts = [`127.0.0.1:${port}`, `localhost:${port}`];
  return ['127.0.0.1', '::ffff:127.0.0.1'].includes(req.socket.remoteAddress)
    && hosts.includes(req.headers.host);
}
