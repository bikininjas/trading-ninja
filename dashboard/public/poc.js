
const get = id => document.getElementById(`poc-${id}`);
const set = (id, value) => { get(id).textContent = value; };
const eur = new Intl.NumberFormat('fr-FR', { style: 'currency', currency: 'EUR' });
const percent = new Intl.NumberFormat('fr-FR', { style: 'percent', maximumFractionDigits: 2 });
const when = new Intl.DateTimeFormat('fr-FR', { dateStyle: 'short', timeStyle: 'short' });
const formatEur = value => value == null ? '—' : eur.format(Number(value));
const formatPercent = value => value == null ? '—' : percent.format(Number(value) / 100);
const formatDate = ms => ms ? when.format(new Date(ms)) : '—';

const reasonLabels = {
  BREAKOUT_H4: 'Cassure H4', REBOUND_H4: 'Rebond H4',
  STOP_LOSS: 'Stop', TAKE_PROFIT: 'Objectif', TIME_EXIT: 'Durée maximale',
};

function update(data) {
  const heartbeat = data.last_poll?.at_ms;
  const warning = /unavailable|incomplete|pending/.test(data.last_poll?.status ?? '');
  const stale = heartbeat && Date.now() - heartbeat > 12 * 60_000;
  set('status', heartbeat
    ? `Dernier passage du moteur à ${formatDate(heartbeat)}${stale ? ' · Suivi en retard' : ''}${warning ? ' · Position à vérifier' : ''}`
    : 'En attente du premier cycle');
  set('equity', formatEur(data.equity_eur));
  set('return', `${formatEur(data.net_eur)} (${formatPercent(data.return_pct)})`);
  set('drawdown', formatPercent(data.drawdown_max_pct));
  set('fees', formatEur(data.fees_paid_eur));

  const open = data.open_position;
  set('position', open
    ? `${open.symbol} · ${open.amount} unités · Valeur nette ${formatEur(open.mark)}${open.pending_exit ? ' · Sortie en attente' : ''}`
    : 'Aucune position ouverte.');

  const scan = data.last_scan;
  set('scan', scan?.close_ms
    ? `${formatDate(scan.close_ms)} · ${scan.observed} paires analysées sur ${scan.universe?.eligible ?? '—'} éligibles`
    : 'Aucun scan enregistré.');
  get('signals').replaceChildren(...(scan?.signals ?? []).map(item => {
    const li = document.createElement('li');
    li.textContent = `${item.symbol} · ${reasonLabels[item.setup] ?? item.setup}`;
    return li;
  }));

  const trades = [...(data.last_trades ?? [])].reverse();
  set('trade-count', `(${data.closed_trades ?? 0})`);
  get('trade-empty').hidden = trades.length > 0;
  get('trade-table').hidden = trades.length === 0;
  get('trades').replaceChildren(...trades.map(item => {
    const tr = document.createElement('tr');
    for (const value of [
      item.symbol, formatDate(item.closed_at), reasonLabels[item.reason] ?? item.reason, formatEur(item.pnl),
    ]) {
      const td = document.createElement('td');
      td.textContent = value;
      tr.append(td);
    }
    return tr;
  }));
}

async function refresh() {
  const button = get('refresh');
  if (button.disabled) return;
  button.disabled = true;
  try {
    const response = await fetch('/api/poc/report', { cache: 'no-store' });
    if (response.status === 401) return location.assign('/login');
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    update(await response.json());
  } catch {
    set('status', 'Journal momentanément indisponible.');
  } finally {
    button.disabled = false;
  }
}

get('refresh').addEventListener('click', refresh);
refresh();
setInterval(refresh, 60_000);
