const CITIES = {
  'Москва': { price: 300, days: 1, label: 'Москва' },
  'Санкт-Петербург': { price: 450, days: 2, label: 'Санкт-Петербург' },
  'Другой город': { price: 700, days: 5, label: 'Другой город' },
};

const cityInput = document.getElementById('city');
const weightInput = document.getElementById('weight');
const sumInput = document.getElementById('sum');
const promoInput = document.getElementById('promo');
const expressInput = document.getElementById('express');
const expressLabel = document.getElementById('expressLabel');
const form = document.getElementById('calcForm');
const formResult = document.getElementById('formResult');

function readWeight(raw) {
  return Number(String(raw).trim().replace(/,/g, ''));
}

function readSum(raw) {
  const text = String(raw).trim().replace(/\s/g, '').replace(',', '.');
  if (text === '') return NaN;
  return Number(text);
}

function formatMoney(value) {
  return `${new Intl.NumberFormat('ru-RU').format(value)} ₽`;
}

function formatDays(days) {
  const mod10 = days % 10;
  const mod100 = days % 100;
  if (mod10 === 1 && mod100 !== 11) return `${days} день`;
  if (mod10 >= 2 && mod10 <= 4 && (mod100 < 12 || mod100 > 14)) return `${days} дня`;
  return `${days} дней`;
}

function syncExpress() {
  const weight = readWeight(weightInput.value);
  const locked = Number.isFinite(weight) && weight >= 10;
  expressInput.disabled = locked;
  expressLabel.classList.toggle('is-locked', locked);
  if (locked) expressInput.checked = false;
}

function quoteForm() {
  const city = CITIES[cityInput.value];
  const weight = readWeight(weightInput.value);
  const sum = readSum(sumInput.value);
  const promo = String(promoInput.value);

  if (!Number.isFinite(weight) || weight <= 0) {
    return { error: 'Вес должен быть больше 0 и не больше 30 кг' };
  }
  if (weight > 30) {
    return { error: 'Вес должен быть больше 0' };
  }
  if (!city) return { error: 'Выберите город' };
  if (!Number.isFinite(sum) || sum < 0) {
    return { error: 'Сумма заказа должна быть числом от 0' };
  }
  if (expressInput.checked && weight > 10) {
    return { error: 'Экспресс доступен только при весе не больше 10 кг' };
  }
  if (promo !== '' && promo.toUpperCase() !== 'SALE10') {
    return { error: 'Неизвестный промокод' };
  }

  let price = city.price;
  let days = city.days;
  if (expressInput.checked) {
    price *= 2;
    days = 1;
  }
  if (sum >= 5000) price = 0;
  if (promo.toUpperCase() === 'SALE10') price *= 0.9;
  return { price: Math.round(price), days, city: city.label };
}

function showForm(result) {
  formResult.replaceChildren();
  if (result.error) {
    formResult.dataset.state = 'err';
    const note = document.createElement('p');
    note.className = 'ticket-error';
    note.textContent = result.error;
    formResult.appendChild(note);
    return;
  }
  formResult.dataset.state = 'ok';
  const kicker = document.createElement('p');
  kicker.className = 'ticket-kicker';
  kicker.textContent = 'Стоимость и срок';
  const price = document.createElement('p');
  price.className = 'ticket-price';
  price.textContent = formatMoney(result.price);
  const meta = document.createElement('p');
  meta.className = 'ticket-meta';
  meta.textContent = `${formatDays(result.days)} · ${result.city}`;
  formResult.append(kicker, price, meta);
}

weightInput.addEventListener('input', syncExpress);
form.addEventListener('submit', (event) => {
  event.preventDefault();
  syncExpress();
  showForm(quoteForm());
});
syncExpress();

function paintStatus(node, status) {
  node.textContent = String(status);
  if (status >= 500) node.dataset.kind = 'bad';
  else if (status >= 400) node.dataset.kind = 'warn';
  else node.dataset.kind = 'ok';
}

const apiBody = document.getElementById('apiBody');
const apiStatus = document.getElementById('apiStatus');
const apiOut = document.getElementById('apiOut');

document.getElementById('apiSend').addEventListener('click', async () => {
  apiOut.textContent = 'Считаем…';
  let payload;
  try {
    payload = JSON.parse(apiBody.value);
  } catch {
    apiStatus.textContent = '—';
    delete apiStatus.dataset.kind;
    apiOut.textContent = 'Это не JSON. Проверьте запятые и кавычки.';
    return;
  }
  try {
    const response = await fetch('/api/delivery', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    paintStatus(apiStatus, response.status);
    const text = await response.text();
    try {
      apiOut.textContent = JSON.stringify(JSON.parse(text), null, 2);
    } catch {
      apiOut.textContent = text;
    }
  } catch {
    apiStatus.textContent = '—';
    delete apiStatus.dataset.kind;
    apiOut.textContent = 'Сервер не ответил. Запустите node server.js и откройте страницу с него.';
  }
});

const csvText = document.getElementById('csvText');
const csvFile = document.getElementById('csvFile');
const csvFileName = document.getElementById('csvFileName');
const csvStatus = document.getElementById('csvStatus');
const csvOut = document.getElementById('csvOut');

csvFile.addEventListener('change', () => {
  const file = csvFile.files && csvFile.files[0];
  csvFileName.textContent = file ? file.name : 'или выберите файл — тогда считается он, а не текст выше';
});

function csvCell(text) {
  const cell = document.createElement('td');
  cell.textContent = text === undefined || text === null || text === '' ? '—' : String(text);
  return cell;
}

function renderCsv(data) {
  csvOut.replaceChildren();
  if (!data || typeof data !== 'object') {
    const note = document.createElement('p');
    note.className = 'ticket-error';
    note.textContent = 'Ответ не похож на JSON.';
    csvOut.appendChild(note);
    return;
  }
  if (data.error && !Array.isArray(data.rows)) {
    const note = document.createElement('p');
    note.className = 'ticket-error';
    note.textContent = data.error;
    csvOut.appendChild(note);
    return;
  }
  if (data.message && (!Array.isArray(data.rows) || data.rows.length === 0)) {
    const note = document.createElement('p');
    note.className = 'ticket-error';
    note.textContent = data.message;
    csvOut.appendChild(note);
    return;
  }

  const table = document.createElement('table');
  const head = document.createElement('thead');
  const headRow = document.createElement('tr');
  ['Строка', 'Город', 'Вес', 'Сумма', 'Промокод', 'Экспресс', 'Цена', 'Срок', 'Комментарий'].forEach((title) => {
    const cell = document.createElement('th');
    cell.textContent = title;
    headRow.appendChild(cell);
  });
  head.appendChild(headRow);
  table.appendChild(head);

  const body = document.createElement('tbody');
  data.rows.forEach((row) => {
    const tr = document.createElement('tr');
    tr.append(
      csvCell(row.line),
      csvCell(row.city),
      csvCell(row.weight),
      csvCell(row.sum),
      csvCell(row.promo),
      csvCell(row.express),
      csvCell(row.price === undefined || row.price === null ? null : formatMoney(row.price)),
      csvCell(row.days === undefined || row.days === null ? null : formatDays(row.days)),
      csvCell(row.error),
    );
    body.appendChild(tr);
  });
  table.appendChild(body);
  csvOut.appendChild(table);
}

document.getElementById('csvSend').addEventListener('click', async () => {
  csvOut.replaceChildren();
  const pending = document.createElement('p');
  pending.className = 'muted';
  pending.textContent = 'Считаем…';
  csvOut.appendChild(pending);

  let text = csvText.value;
  const file = csvFile.files && csvFile.files[0];
  if (file) {
    try {
      text = await file.text();
    } catch {
      csvStatus.textContent = '—';
      csvOut.replaceChildren();
      const note = document.createElement('p');
      note.className = 'ticket-error';
      note.textContent = 'Не удалось прочитать файл.';
      csvOut.appendChild(note);
      return;
    }
  }

  try {
    const response = await fetch('/api/delivery/batch', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ csv: text }),
    });
    paintStatus(csvStatus, response.status);
    const raw = await response.text();
    try {
      renderCsv(JSON.parse(raw));
    } catch {
      csvOut.replaceChildren();
      const note = document.createElement('p');
      note.className = 'ticket-error';
      note.textContent = raw || 'Пустой ответ';
      csvOut.appendChild(note);
    }
  } catch {
    csvStatus.textContent = '—';
    delete csvStatus.dataset.kind;
    csvOut.replaceChildren();
    const note = document.createElement('p');
    note.className = 'ticket-error';
    note.textContent = 'Сервер не ответил. Запустите node server.js и откройте страницу с него.';
    csvOut.appendChild(note);
  }
});
