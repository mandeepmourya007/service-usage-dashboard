import { loadUsage } from './api.js';
import { bindFilters, readFilters } from './filters.js';
import { renderTrend } from './visualizations.js';
import { renderServiceComparison } from './comparison.js';

const el = (selector) => document.querySelector(selector);
const number = new Intl.NumberFormat('en-US');
const usd = new Intl.NumberFormat('en-US', { style: 'currency', currency: 'USD' });
let knownServices = false;
let currentPage = 1;
const pageSize = 10;
let currentRows = [];
let selectedComparison = 'requests';

function render(data) {
  el('#requests').textContent = number.format(data.summary.requests);
  el('#error-rate').textContent = `${(data.summary.error_rate * 100).toFixed(2)}%`;
  el('#errors-count').textContent = number.format(data.summary.errors);
  el('#spend').textContent = usd.format(data.summary.spend);
  if (!knownServices) {
    const select = el('#service');
    data.services.forEach((service) => select.add(new Option(service, service)));
    knownServices = true;
  }
  renderTrend(data.rows);
  renderServiceComparison(data.rows, selectedComparison);
  currentRows = data.rows;
  currentPage = 1;
  renderTable();
  const alert = el('#alert');
  if (data.alert) {
    alert.hidden = false;
    alert.innerHTML = `<span class="alert-symbol">↗</span><div><strong>Worth a closer look</strong><p><b>${escapeHtml(data.alert.service)}</b> error rate rose from ${(data.alert.previous_error_rate * 100).toFixed(2)}% to ${(data.alert.current_error_rate * 100).toFixed(2)}% over the latest 7 days.</p></div><span class="alert-tag">TRENDING UP</span>`;
  } else alert.hidden = true;
  el('#updated').textContent = `Updated ${new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}`;
}

function renderTable() {
  const total = currentRows.length;
  const pages = Math.max(1, Math.ceil(total / pageSize));
  currentPage = Math.min(currentPage, pages);
  const visible = currentRows.slice((currentPage - 1) * pageSize, currentPage * pageSize);
  el('#row-count').textContent = `${number.format(total)} ${total === 1 ? 'day' : 'days'}`;
  el('#table-body').replaceChildren(...visible.map((row) => {
    const tr = document.createElement('tr');
    const rateClass = row.error_rate > 0.01 ? 'rate-high' : row.error_rate > 0.005 ? 'rate-mid' : 'rate-good';
    const cells = [
      `<span class="service-mark">${escapeHtml(row.service.slice(0, 1).toUpperCase())}</span><strong>${escapeHtml(row.service)}</strong>`,
      formatDate(row.date), number.format(row.requests), `<span class="rate ${rateClass}">${(row.error_rate * 100).toFixed(2)}%</span>`,
      row.p95_ms === null ? '<span class="muted">Unavailable</span>' : `${number.format(row.p95_ms)} <span class="muted">ms</span>`, usd.format(row.spend)
    ];
    cells.forEach((value) => { const td = document.createElement('td'); td.innerHTML = value; tr.append(td); });
    return tr;
  }));
  el('#empty').hidden = total > 0;
  el('.table-scroll').hidden = total === 0;
  const pagination = el('#pagination');
  pagination.hidden = total <= pageSize;
  el('#page-info').textContent = total ? `Showing ${(currentPage - 1) * pageSize + 1}–${Math.min(currentPage * pageSize, total)} of ${number.format(total)} days` : 'No rows';
  el('#previous-page').disabled = currentPage <= 1;
  el('#next-page').disabled = currentPage >= pages;
}

function formatDate(value) { return new Date(`${value}T00:00:00Z`).toLocaleDateString('en-US', { month: 'short', day: 'numeric', timeZone: 'UTC' }); }
function escapeHtml(value) { return value.replace(/[&<>"']/g, (char) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[char])); }

async function refresh() {
  const status = el('#status');
  status.hidden = false; status.className = 'status'; status.textContent = 'Loading service usage…';
  try { render(await loadUsage(readFilters())); status.hidden = true; }
  catch (error) { status.className = 'status status-error'; status.textContent = `${error.message}. Check the data file and refresh.`; }
}

bindFilters(() => { currentPage = 1; refresh(); });
el('#previous-page').addEventListener('click', () => { currentPage -= 1; renderTable(); });
el('#next-page').addEventListener('click', () => { currentPage += 1; renderTable(); });
document.querySelectorAll('.comparison-choice').forEach((button) => button.addEventListener('click', () => {
  selectedComparison = button.dataset.metric;
  document.querySelectorAll('.comparison-choice').forEach((choice) => {
    const active = choice === button;
    choice.classList.toggle('selected', active);
    choice.setAttribute('aria-pressed', String(active));
  });
  renderServiceComparison(currentRows, selectedComparison);
}));
el('#refresh').addEventListener('click', refresh);
refresh();
