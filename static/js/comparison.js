const countFormat = new Intl.NumberFormat('en-US');
const moneyFormat = new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD', maximumFractionDigits: 0 });

export function renderServiceComparison(rows, metric = 'requests') {
  const mount = document.querySelector('#service-comparison');
  const services = new Map();
  rows.forEach((row) => {
    const item = services.get(row.service) || { requests: 0, errors: 0, spend: 0 };
    item.requests += row.requests;
    item.errors += row.errors;
    item.spend += row.spend;
    services.set(row.service, item);
  });
  const items = [...services.entries()].map(([name, totals]) => ({
    name, ...totals, value: metric === 'error_rate' ? (totals.requests ? totals.errors / totals.requests : 0) : totals[metric],
  })).sort((a, b) => b.value - a.value || a.name.localeCompare(b.name));
  mount.replaceChildren();
  if (!items.length) {
    const empty = document.createElement('div');
    empty.className = 'comparison-empty';
    empty.textContent = 'No service data matches these filters.';
    mount.append(empty);
    return;
  }
  const max = Math.max(...items.map((item) => item.value), 0.00001);
  items.forEach((item, index) => {
    const row = document.createElement('div');
    row.className = 'comparison-row';
    const name = document.createElement('span');
    name.className = 'comparison-name';
    name.textContent = item.name;
    const track = document.createElement('div');
    track.className = 'comparison-track';
    const bar = document.createElement('div');
    bar.className = `comparison-bar${index === 0 ? ' comparison-bar-top' : ''}`;
    bar.style.width = `${Math.max(item.value > 0 ? 1 : 0, item.value / max * 100)}%`;
    bar.title = `${item.name}: ${display(item.value, metric)}`;
    track.append(bar);
    const value = document.createElement('span');
    value.className = 'comparison-value';
    value.textContent = display(item.value, metric);
    row.append(name, track, value);
    mount.append(row);
  });
}

function display(value, metric) {
  if (metric === 'error_rate') return `${(value * 100).toFixed(2)}%`;
  if (metric === 'spend') return moneyFormat.format(value);
  return countFormat.format(value);
}
