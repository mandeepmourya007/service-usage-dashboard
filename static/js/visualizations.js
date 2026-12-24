const number = new Intl.NumberFormat('en-US');

export function renderTrend(rows) {
  const mount = document.querySelector('#trend-chart');
  const summary = document.querySelector('#trend-summary');
  if (!rows.length) {
    mount.innerHTML = '<div class="chart-empty">Choose a filter with data to see the daily trend.</div>';
    summary.textContent = '';
    return;
  }
  const byDate = new Map();
  rows.forEach((row) => {
    const point = byDate.get(row.date) || { requests: 0, errors: 0 };
    point.requests += row.requests;
    point.errors += row.errors;
    byDate.set(row.date, point);
  });
  const data = [...byDate.entries()].sort(([a], [b]) => a.localeCompare(b)).map(([date, point]) => ({
    date, requests: point.requests, errorRate: point.requests ? point.errors / point.requests * 100 : 0,
  }));
  const width = Math.max(620, data.length * 34);
  const height = 210, left = 58, right = 50, top = 16, bottom = 34;
  const plotWidth = width - left - right, plotHeight = height - top - bottom;
  const maxRequests = Math.max(1, ...data.map((point) => point.requests)) * 1.15;
  const maxRate = Math.max(0.1, ...data.map((point) => point.errorRate)) * 1.2;
  const x = (index) => left + (data.length === 1 ? plotWidth / 2 : index * plotWidth / (data.length - 1));
  const yRequests = (value) => top + plotHeight - value / maxRequests * plotHeight;
  const yRate = (value) => top + plotHeight - value / maxRate * plotHeight;
  const step = Math.max(1, Math.ceil(data.length / 6));
  const grid = [0, 1, 2, 3].map((index) => {
    const y = top + index * plotHeight / 3;
    const val = Math.round(maxRequests * (3 - index) / 3);
    return `<line x1="${left}" y1="${y}" x2="${width - right}" y2="${y}" class="chart-grid"/><text x="${left - 8}" y="${y + 3}" text-anchor="end" class="chart-axis">${compact(val)}</text>`;
  }).join('');
  const bars = data.map((point, index) => {
    const barWidth = Math.min(14, Math.max(4, plotWidth / data.length * 0.52));
    const y = yRequests(point.requests);
    return `<rect x="${x(index) - barWidth / 2}" y="${y}" width="${barWidth}" height="${Math.max(1, top + plotHeight - y)}" rx="2" class="chart-bar"><title>${point.date}: ${number.format(point.requests)} requests</title></rect>`;
  }).join('');
  const linePoints = data.map((point, index) => `${x(index)},${yRate(point.errorRate)}`).join(' ');
  const dots = data.map((point, index) => `<circle cx="${x(index)}" cy="${yRate(point.errorRate)}" r="2.5" class="chart-point"><title>${point.date}: ${point.errorRate.toFixed(2)}% error rate</title></circle>`).join('');
  const labels = data.map((point, index) => index % step === 0 || index === data.length - 1
    ? `<text x="${x(index)}" y="${height - 9}" text-anchor="middle" class="chart-axis">${shortDate(point.date)}</text>` : '').join('');
  const rateLabels = [0, 1, 2, 3].map((index) => {
    const y = top + index * plotHeight / 3;
    return `<text x="${width - right + 8}" y="${y + 3}" class="chart-axis">${(maxRate * (3 - index) / 3).toFixed(1)}%</text>`;
  }).join('');
  mount.innerHTML = `<svg viewBox="0 0 ${width} ${height}" role="img" aria-label="Daily requests shown as blue bars and error rate shown as a line. Left axis is request count; right axis is error rate percent."><text x="${left}" y="10" class="chart-axis">REQUESTS</text><text x="${width - right}" y="10" text-anchor="end" class="chart-axis">ERROR RATE</text>${grid}${bars}<polyline points="${linePoints}" class="chart-line"/>${dots}${labels}${rateLabels}</svg>`;
  if (data.length > 1) {
    const first = data[0], last = data[data.length - 1];
    const delta = last.requests - first.requests;
    const trendText = delta === 0 ? 'about the same' : `${delta > 0 ? 'up' : 'down'} ${Math.abs(delta / Math.max(first.requests, 1) * 100).toFixed(1)}%`;
    summary.textContent = `On ${shortDate(last.date)}, requests were ${number.format(last.requests)} (${trendText} from ${shortDate(first.date)}). Error rate was ${last.errorRate.toFixed(2)}%.`;
  } else summary.textContent = `${shortDate(data[0].date)}: ${number.format(data[0].requests)} requests, ${data[0].errorRate.toFixed(2)}% error rate.`;
}

function compact(value) { return Intl.NumberFormat('en-US', { notation: 'compact', maximumFractionDigits: 1 }).format(value); }
function shortDate(value) { return new Date(`${value}T00:00:00Z`).toLocaleDateString('en-US', { month: 'short', day: 'numeric', timeZone: 'UTC' }); }
