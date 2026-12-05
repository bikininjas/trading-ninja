
const el = id => document.getElementById(id);
const set = (id, value) => { el(id).textContent = value; };
const eur = new Intl.NumberFormat('fr-FR', { style: 'currency', currency: 'EUR' });
const price = new Intl.NumberFormat('fr-FR', { maximumSignificantDigits: 7 });
const percent = new Intl.NumberFormat('fr-FR', { style: 'percent', maximumFractionDigits: 2 });
const time = new Intl.DateTimeFormat('fr-FR', { dateStyle: 'short', timeStyle: 'short' });
const date = new Intl.DateTimeFormat('fr-FR', { day: 'numeric', month: 'short' });
const money = value => value == null ? '—' : eur.format(Number(value));
const pct = value => value == null ? '—' : percent.format(Number(value));
const when = value => value ? time.format(new Date(value)) : '—';

let current;
let watchlist = [];
let marketCatalogue = new Set();
let selected;
let interval = 240;
let chartRequest = 0;
let bars = [];
let chartGeometry;
let busy = false;
let startUntil = 0;

const explanations = {
  BREAKOUT_H4: 'Cassure du plus haut des 18 bougies précédentes',
  REBOUND_H4: 'Rebond au-dessus de l’EMA20',
  SIZING_BELOW_EXCHANGE_MINIMUM: 'Quantité calculée sous le minimum Kraken',
  EXCHANGE_MIN_NOTIONAL_FAILED: 'Montant calculé sous le minimum Kraken',
  REJECTED_COUNTER_TREND_EMA200: 'Tendance insuffisante à la revalidation',
  RISK_LIMIT_EXCEEDED: 'Budget de risque ou rapport gain/risque insuffisant',
  CIRCUIT_BREAKER_DAILY_DRAWDOWN: 'Limite de perte intrajournalière atteinte',
  MARKET_EXECUTION_CHECK: 'Prix, spread, profondeur ou sélection modifiés',
};
const explains = code => explanations[code] ?? code ?? '—';

async function api(route, body) {
  const response = await fetch('/api/kraken/' + route, {
    cache: 'no-store',
    ...(body === undefined ? {} : {
      method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body),
    }),
  });
  if (response.status === 401) {
    location.assign('/login');
    throw new Error('Session expirée');
  }
  const data = await response.json();
  if (!response.ok) throw new Error(data.error ?? 'Requête indisponible');
  return data;
}

function feedback(message, error = false) {
  const node = el('feedback');
  node.hidden = false;
  node.dataset.error = String(error);
  node.textContent = message;
}

function fit(id) {
  const canvas = el(id);
  const width = canvas.clientWidth;
  const height = canvas.clientHeight;
  const scale = window.devicePixelRatio || 1;
  canvas.width = width * scale;
  canvas.height = height * scale;
  const ctx = canvas.getContext('2d');
  ctx.scale(scale, scale);
  ctx.font = '11px system-ui, sans-serif';
  return { ctx, width, height };
}

function drawCandles() {
  const { ctx, width, height } = fit('candles');
  chartGeometry = undefined;
  if (!bars.length || width < 100) return;
  const left = 9;
  const right = width - 63;
  const top = 21;
  const bottom = height - 57;
  const peak = Math.max(...bars.map(bar => Number(bar.high)));
  const low = Math.min(...bars.map(bar => Number(bar.low)));
  const padding = Math.max((peak - low) * 0.06, peak * 0.00005);
  const span = peak - low + padding * 2;
  const vmax = Math.max(1, ...bars.map(bar => Number(bar.volume)));
  const step = (right - left) / bars.length;
  const bodyWidth = Math.max(1, step * 0.71);
  const y = value => top + (peak + padding - Number(value)) / span * (bottom - top);
  ctx.textBaseline = 'middle';
  for (let i = 0; i <= 4; i++) {
    const value = peak + padding - span * i / 4;
    const floor = y(value);
    ctx.strokeStyle = '#303d36';
    ctx.beginPath(); ctx.moveTo(left, floor); ctx.lineTo(right, floor); ctx.stroke();
    ctx.fillStyle = '#a3b2a9';
    ctx.fillText(price.format(value), right + 5, floor);
  }
  for (const [i, bar] of bars.entries()) {
    const x = left + (i + 0.5) * step;
    const green = Number(bar.close) >= Number(bar.open);
    const color = green ? '#8be7ab' : '#f78b87';
    ctx.strokeStyle = color;
    ctx.fillStyle = color;
    ctx.beginPath(); ctx.moveTo(x, y(bar.high)); ctx.lineTo(x, y(bar.low)); ctx.stroke();
    ctx.fillRect(x - bodyWidth / 2, Math.min(y(bar.open), y(bar.close)),
      bodyWidth, Math.max(1, Math.abs(y(bar.open) - y(bar.close))));
    const volume = Number(bar.volume) / vmax * 24;
    ctx.globalAlpha = 0.3;
    ctx.fillRect(x - bodyWidth / 2, height - 22 - volume, bodyWidth, volume);
    ctx.globalAlpha = 1;
    const labels = width < 440 ? 3 : 6;
    if (i % Math.ceil(bars.length / labels) === 0) {
      ctx.fillStyle = '#a3b2a9';
      ctx.fillText(date.format(new Date(bar.time * 1000)), x, height - 10);
    }
  }

  const trades = [...(current?.closed ?? []), ...(current?.position ? [current.position] : [])];
  for (const trade of trades) {
    if (trade.symbol !== selected) continue;
    for (const [at, fill, tag, color] of [
      [trade.opened_at, trade.entry_price, 'A', '#8be7ab'],
      [trade.closed_at, trade.exit_price, 'V', '#f78b87'],
    ]) {
      if (!at || !fill) continue;
      const seconds = Date.parse(at) / 1000;
      const i = bars.findIndex(bar => seconds >= bar.time && seconds < bar.time + interval * 60);
      if (i < 0 || y(fill) < top || y(fill) > bottom) continue;
      const x = left + (i + 0.5) * step;
      ctx.fillStyle = color;
      ctx.beginPath(); ctx.arc(x, y(fill), 6, 0, Math.PI * 2); ctx.fill();
      ctx.fillStyle = '#111413';
      ctx.fillText(tag, x - 3.5, y(fill));
    }
  }
  chartGeometry = { left, step };
}

function drawEquity() {
  const { ctx, width, height } = fit('equity-chart');
  const points = (current?.equity_curve ?? []).map(row => Number(row.equity_quote));
  el('equity-empty').hidden = points.length > 1;
  if (points.length <= 1) return;
  const min = Math.min(...points);
  const max = Math.max(...points);
  const pad = Math.max((max - min) * .10, .01);
  const y = value => 12 + (max + pad - value) / (max - min + 2 * pad) * (height - 24);
  ctx.strokeStyle = '#92e8b3';
  ctx.lineWidth = 2;
  ctx.beginPath();
  points.forEach((value, i) => {
    const x = 3 + i / (points.length - 1) * (width - 63);
    if (i === 0) ctx.moveTo(x, y(value)); else ctx.lineTo(x, y(value));
  });
  ctx.stroke();
  ctx.fillStyle = '#a3b2a9';
  ctx.fillText(money(max), width - 54, 16);
  ctx.fillText(money(min), width - 54, height - 11);
}

el('candles').addEventListener('pointermove', event => {
  if (!chartGeometry) return;
  const i = Math.floor((event.offsetX - chartGeometry.left) / chartGeometry.step);
  const node = el('chart-tooltip');
  node.hidden = !bars[i];
  const bar = bars[i];
  if (bar) node.textContent =
    `${when(bar.time * 1000)} · O ${price.format(bar.open)} · H ${price.format(bar.high)} · B ${price.format(bar.low)} · C ${price.format(bar.close)} €`;
});
el('candles').addEventListener('pointerleave', () => { el('chart-tooltip').hidden = true; });
new ResizeObserver(drawCandles).observe(el('candles'));
new ResizeObserver(drawEquity).observe(el('equity-chart'));

async function renderMarket(symbol, retain = false) {
  selected = symbol;
  const token = ++chartRequest;
  set('market-title', symbol ?? 'Marchés suivis');
  if (!retain) {
    set('market-price', '—');
    set('market-caption', 'Bougies clôturées Kraken · EUR');
    bars = [];
    drawCandles();
    el('chart-empty').hidden = false;
    set('chart-empty', 'Chargement des bougies…');
  }
  renderWatchlist();
  if (!symbol) {
    set('chart-empty', 'Ajoutez une paire Kraken.');
    return;
  }
  try {
    const data = await api(`candles?symbol=${encodeURIComponent(symbol)}&interval=${interval}`);
    if (token !== chartRequest) return;
    bars = data.bars;
    const first = bars[0];
    const last = bars.at(-1);
    el('chart-empty').hidden = Boolean(last);
    if (!last) return set('chart-empty', 'Historique clôturé indisponible.');
    const move = Number(last.close) / Number(first.open) - 1;
    set('market-price', price.format(last.close) + ' €');
    set('market-caption', `${bars.length} bougies Kraken · Variation ${pct(move)} · Clôture ${when((last.time + interval * 60) * 1000)} · A / V : achat / vente`);
    drawCandles();
  } catch (error) {
    if (token === chartRequest) {
      if (bars.length) set('market-caption', 'Dernières bougies reçues · ' + error.message);
      else set('chart-empty', error.message);
    }
  }
}

function renderWatchlist() {
  set('pair-count', '(' + watchlist.length + ' / 24)');
  const positionPair = current?.position?.symbol;
  const chartSymbols = [...new Set([...watchlist, ...(positionPair ? [positionPair] : [])])];
  el('market-chips').replaceChildren(...chartSymbols.map(symbol => {
    const button = document.createElement('button');
    button.type = 'button';
    button.setAttribute('aria-pressed', String(symbol === selected));
    button.textContent = symbol;
    button.addEventListener('click', () => renderMarket(symbol));
    return button;
  }));
  el('watchlist-items').replaceChildren(...watchlist.map(symbol => {
    const item = document.createElement('li');
    const remove = document.createElement('button');
    remove.type = 'button';
    remove.textContent = '×';
    remove.setAttribute('aria-label', 'Retirer ' + symbol);
    remove.disabled = watchlist.length <= 1;
    remove.addEventListener('click', () => saveWatchlist(watchlist.filter(value => value !== symbol)));
    item.append(symbol, remove);
    return item;
  }));
}

async function saveWatchlist(symbols) {
  if (busy) return;
  busy = true;
  try {
    const result = await api('watchlist', { symbols });
    watchlist = result.watchlist;
    renderWatchlist();
    if (!watchlist.includes(selected)) renderMarket(watchlist[0]);
    feedback('Paires enregistrées. Les prochaines entrées utiliseront cette sélection.');
  } catch (error) {
    feedback(error.message, true);
  } finally {
    busy = false;
  }
}

function renderJournal(recent) {
  const signals = (recent?.signals ?? []).map(row => [row.created_at, row.symbol, row.action, explains(row.thesis)]);
  const risk = (recent?.evaluations ?? []).map(row => [row.created_at, row.symbol,
    row.approved ? 'Risque approuvé' : 'Entrée refusée', explains(row.rejection_code)]);
  const orders = (recent?.orders ?? []).map(row => [row.created_at, row.symbol, `${row.purpose} · ${row.status}`,
    row.average_fill_price == null ? '—' : price.format(row.average_fill_price) + ' €']);
  const rows = [...signals, ...risk, ...orders].sort((a, b) => Date.parse(b[0]) - Date.parse(a[0]));
  el('journal-empty').hidden = rows.length > 0;
  el('journal').replaceChildren(...rows.map(([at, symbol, event, reason]) => {
    const tr = document.createElement('tr');
    for (const value of [when(at), symbol, event, reason]) {
      const cell = document.createElement('td');
      cell.textContent = value ?? '—';
      tr.appendChild(cell);
    }
    return tr;
  }));
  const latest = rows[0];
  set('decision-summary', latest
    ? `${latest[1]} · ${latest[2]}. ${latest[3]}`
    : 'Le bot recherche une cassure ou un rebond H4. Avant l’achat, il revérifie le prix, le volume, le carnet et le risque.');
}

function render(data) {
  current = data;
  watchlist = data.watchlist ?? watchlist;
  set('cash', money(data.account?.eur_available));
  set('pnl', money(data.pnl?.net_pnl));
  set('trades', data.pnl?.total_trades ?? '—');
  set('wins', 'Taux de réussite ' + (data.pnl?.total_trades
    ? pct(data.pnl.wins / data.pnl.total_trades) : '—'));
  set('fees', money(data.pnl?.fees));
  set('drawdown', pct(data.drawdowns?.from_hwm));
  set('orders', data.account?.open_orders ?? '—');
  set('risk', pct(data.risk?.per_trade));
  set('exposure', pct(data.risk?.max_exposure));
  set('cap', money(data.risk?.max_order_eur));
  set('verified', when(data.account?.verified_at));
  if (data.engine_online) startUntil = 0;
  const starting = Date.now() < startUntil;
  set('engine-state', data.engine_online ? 'Moteur connecté' : starting ? 'Démarrage' : 'Moteur arrêté');
  el('engine-state').dataset.active = String(data.engine_online);
  const locked = ['EMERGENCY_HALT', 'LOCKED_CIRCUIT_BREAKER'].includes(data.state);
  set('engine-help', locked ? 'Coupe-circuit déclenché. Consultez le journal.'
    : data.entries_enabled && data.engine_online ? 'Entrées réelles autorisées sur les paires sélectionnées.'
      : 'Achats suspendus. Une position existante reste protégée par son stop Kraken.');
  el('start').disabled = data.engine_online || starting || !data.account;
  el('resume').disabled = !data.engine_online || data.entries_enabled || locked || !data.account;
  el('pause').disabled = !data.entries_enabled;
  const held = data.position;
  set('position-status', held ? 'Ouverte' : 'À plat');
  set('position-summary', held
    ? `${held.symbol} · ${held.amount} unités · Entrée ${price.format(held.entry_price)} € · Stop ${price.format(held.stop_loss_price)} €`
    : 'Aucune position réelle gérée par le bot.');
  drawEquity();
  if (selected) { renderWatchlist(); drawCandles(); } else renderMarket(watchlist[0]);
  renderJournal(data.recent);
}

let refreshing;
function refresh() {
  if (refreshing) return refreshing;
  refreshing = api('status').then(render).catch(error => feedback(error.message, true))
    .finally(() => { refreshing = undefined; });
  return refreshing;
}

async function action(name, password, confirmation) {
  try {
    const result = await api('action', { action: name, password, confirmation });
    if (result.starting) startUntil = Date.now() + 55_000;
    if (el('confirm').open) el('confirm').close();
    feedback({
      start: 'Surveillance réelle en démarrage. Les achats restent suspendus.',
      resume: 'Achats réels autorisés sur les paires de la sélection.',
      pause: 'Nouvelles entrées suspendues.',
      check: 'Droits Kraken vérifiés et compte rapproché avec le journal.',
    }[name]);
    await refresh();
  } catch (error) {
    if (el('confirm').open) el('confirm').close();
    feedback(error.message, true);
  }
}

for (const name of ['start', 'resume']) {
  el(name).addEventListener('click', () => {
    el('confirm-form').reset();
    el('confirm').dataset.action = name;
    set('confirm-title', name === 'start' ? 'Démarrer le moteur réel' : 'Autoriser les achats réels');
    set('confirm-detail', name === 'start'
      ? 'La surveillance démarre avec les entrées suspendues.'
      : 'Le bot pourra envoyer des achats Kraken avec le solde réel de ce compte.');
    el('confirm').showModal();
  });
}
el('confirm-form').addEventListener('submit', event => {
  event.preventDefault();
  const pass = el('confirm-password').value;
  const phrase = el('confirm-phrase').value;
  el('confirm-password').value = '';
  action(el('confirm').dataset.action, pass, phrase);
});
el('cancel').addEventListener('click', () => el('confirm').close());
for (const name of ['check', 'pause']) el(name).addEventListener('click', () => action(name));
el('refresh').addEventListener('click', () => { refresh(); if (selected) renderMarket(selected); });
el('diversify').addEventListener('click', async () => {
  if (busy) return;
  busy = true;
  el('diversify').disabled = true;
  feedback('Analyse des volumes, des spreads et des minimums Kraken…');
  try {
    const result = await api('diversify', {});
    watchlist = result.watchlist;
    renderWatchlist();
    if (!watchlist.includes(selected)) renderMarket(watchlist[0]);
    feedback(`${watchlist.length} paires sélectionnées sur ${result.eligible} éligibles au relevé.`);
  } catch (error) {
    feedback(error.message, true);
  } finally {
    busy = false;
    el('diversify').disabled = false;
  }
});
el('watchlist').addEventListener('submit', event => {
  event.preventDefault();
  const input = el('pair-search');
  const symbol = input.value.trim().toUpperCase();
  if (!marketCatalogue.has(symbol)) return feedback('Choisissez une paire dans le catalogue Kraken.', true);
  if (!watchlist.includes(symbol)) saveWatchlist([...watchlist, symbol]);
  input.value = '';
});
document.querySelectorAll('[data-interval]').forEach(button => button.addEventListener('click', () => {
  interval = Number(button.dataset.interval);
  document.querySelectorAll('[data-interval]').forEach(item =>
    item.setAttribute('aria-pressed', String(item === button)));
  renderMarket(selected);
}));

api('markets').then(markets => {
  marketCatalogue = new Set(markets.map(row => row.symbol));
  el('available-pairs').replaceChildren(...markets.map(row => new Option(row.symbol, row.symbol)));
}).catch(error => feedback(error.message, true));
refresh();
setInterval(() => {
  if (startUntil && Date.now() < startUntil) refresh();
}, 5_000);
setInterval(refresh, 30_000);
setInterval(() => { if (selected) renderMarket(selected, true); }, 60_000);
