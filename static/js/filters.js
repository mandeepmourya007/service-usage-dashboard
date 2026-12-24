export function readFilters() {
  return { search: document.querySelector('#search').value.trim(),
    service: document.querySelector('#service').value,
    start: document.querySelector('#start').value,
    end: document.querySelector('#end').value };
}

export function bindFilters(onChange) {
  ['search', 'service', 'start', 'end'].forEach((id) => {
    const element = document.getElementById(id);
    element.addEventListener(id === 'search' ? 'input' : 'change', () => {
      if (id !== 'search') onChange();
      else { clearTimeout(element.dataset.timer); element.dataset.timer = setTimeout(onChange, 180); }
    });
  });
  document.getElementById('clear').addEventListener('click', () => {
    ['search', 'service', 'start', 'end'].forEach((id) => { document.getElementById(id).value = ''; });
    onChange();
  });
}
