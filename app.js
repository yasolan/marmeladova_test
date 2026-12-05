const CITIES = {
  'Москва': { price: 300, days: 1, label: 'Москва' },
  'Санкт-Петербург': { price: 450, days: 2, label: 'Санкт-Петербург' },
  'Другой город': { price: 700, days: 5, label: 'Другой город' },
};

const BASE = {
  moscow: { price: 300, days: 1, label: 'Москва' },
  spb: { price: 450, days: 2, label: 'Санкт-Петербург' },
  other: { price: 700, days: 5, label: 'Другой город' },
};

const ORDERS = [
  { id: '1042', client: 'Анна Котова', city: 'Москва', phone: '+7 916 010-10-42', address: 'ул. Полевая, 4', status: 'в пути', promo: '' },
  { id: '1048', client: 'Илья Мороз', city: 'Санкт-Петербург', phone: '+7 921 010-10-48', address: 'Лиговский пр., 12', status: 'доставлен', promo: '' },
  { id: '1100', client: 'Склад (служебный)', city: 'Другой город', phone: '+7 900 000-00-07', address: 'внутренний двор, ворота 2', status: 'не для витрины', promo: 'STAFF50' },
];

try {
  localStorage.setItem('authToken', 'staff-7f3a9c');
  localStorage.setItem('role', 'admin');
} catch {
  /* storage can be closed */
}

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

function normalizeCity(value) {
  const s = String(value ?? '')
    .trim()
    .toLowerCase()
    .replace(/ё/g, 'е')
    .replace(/\./g, '')
    .replace(/-/g, ' ')
    .replace(/\s+/g, ' ');
  if (['москва', 'moscow', 'мск'].includes(s)) return 'moscow';
  if ([
    'санкт петербург',
    'saint petersburg',
    'st petersburg',
    'spb',
    'спб',
    'питер',
    'петербург',
  ].includes(s)) return 'spb';
  if (['другой', 'другой город', 'other', 'иной'].includes(s)) return 'other';
  return null;
}

function roundRub(value) {
  return Math.round(value);
}

function quoteCorrect({ city, weight, sum, promo, express }) {
  const cityKey = normalizeCity(city);
  if (!cityKey) return { error: 'Укажите город: Москва, Санкт-Петербург или другой' };
  if (!Number.isFinite(weight) || weight <= 0 || weight > 30) {
    return { error: 'Вес должен быть больше 0 и не больше 30 кг' };
  }
  if (!Number.isFinite(sum) || sum < 0) return { error: 'Сумма заказа должна быть числом от 0' };
  if (express && weight > 10) return { error: 'Экспресс доступен только при весе не больше 10 кг' };
  const promoNorm = String(promo ?? '').trim();
  if (promoNorm && promoNorm.toUpperCase() !== 'SALE10') return { error: 'Неизвестный промокод' };

  const base = BASE[cityKey];
  let price = base.price;
  let days = base.days;
  if (express) {
    price *= 2;
    days = 1;
  }
  if (sum >= 5000 && !express) price = 0;
  if (promoNorm.toUpperCase() === 'SALE10') price *= 0.9;
  return { price: roundRub(price), days, city: base.label };
}

function quoteApi(body) {
  if (body === null || typeof body !== 'object' || Array.isArray(body)) {
    return { status: 400, body: { error: 'Ожидался JSON-объект' } };
  }
  const allowed = ['city', 'weight', 'sum', 'promo', 'express'];
  const extra = Object.keys(body).filter((key) => !allowed.includes(key));
  if (extra.length) return { status: 400, body: { message: `unexpected field: ${extra[0]}` } };
  if (typeof body.weight !== 'number') return { status: 400, body: { message: 'weight must be number' } };

  const weight = body.weight;
  const sum = body.sum === undefined || body.sum === null
    ? NaN
    : Number(String(body.sum).trim().replace(/\s/g, '').replace(',', '.'));
  const promo = String(body.promo ?? '').trim();

  let express = false;
  if (typeof body.express === 'boolean') express = body.express;
  else if (body.express == null || body.express === '') express = false;
  else if (typeof body.express === 'string') {
    const flag = body.express.trim().toLowerCase();
    if (['1', 'true', 'yes', 'да'].includes(flag)) express = true;
    else if (['0', 'false', 'no', 'нет'].includes(flag)) express = false;
    else return { status: 200, body: { message: 'Непонятное значение экспресса' } };
  } else if (body.express === 1) express = true;
  else if (body.express === 0) express = false;
  else return { status: 200, body: { message: 'Непонятное значение экспресса' } };

  const cityKey = normalizeCity(body.city);
  if (!cityKey) return { status: 200, body: { message: 'Укажите город: Москва, Санкт-Петербург или другой' } };
  if (!Number.isFinite(weight) || weight <= 0 || weight > 30) {
    return { status: 200, body: { message: 'Вес должен быть больше 0 и не больше 30 кг' } };
  }
  if (!Number.isFinite(sum) || sum < 0) return { status: 200, body: { message: 'Сумма заказа должна быть числом от 0' } };
  if (express && weight > 10) return { status: 200, body: { message: 'Экспресс доступен только при весе не больше 10 кг' } };
  if (promo && promo.toUpperCase() !== 'SALE10') return { status: 500, body: { error: 'bad promo' } };

  const base = BASE[cityKey];
  let price = base.price;
  let days = base.days;
  if (express) {
    price *= 2;
    days = 1;
  }
  if (sum > 5000 && !express) price = 0;
  if (promo.toUpperCase() === 'SALE10') price *= 0.9;
  return { status: 200, body: { price: roundRub(price), days, city: base.label } };
}

function splitComma(line) {
  const cells = [];
  let current = '';
  let quoted = false;
  for (let i = 0; i < line.length; i += 1) {
    const ch = line[i];
    if (quoted) {
      if (ch === '"') {
        if (line[i + 1] === '"') {
          current += '"';
          i += 1;
        } else quoted = false;
      } else current += ch;
    } else if (ch === '"') quoted = true;
    else if (ch === ',') {
      cells.push(current.trim());
      current = '';
    } else current += ch;
  }
  cells.push(current.trim());
  return cells;
}

function parseExpressFlag(raw) {
  const flag = String(raw ?? '').trim().toLowerCase();
  if (flag === '' || ['0', 'нет', 'no', 'false'].includes(flag)) return false;
  if (['1', 'да', 'yes', 'true', 'экспресс'].includes(flag)) return true;
  return null;
}

function parseNumberCell(raw) {
  const text = String(raw ?? '').trim().replace(/\s/g, '');
  if (text === '') return NaN;
  return Number(text.replace(',', '.'));
}

function splitLines(text) {
  const clean = String(text ?? '').replace(/^\uFEFF/, '').replace(/\r\n/g, '\n').replace(/\r/g, '\n');
  const all = clean.split('\n');
  if (all.length && all[all.length - 1] === '') all.pop();
  return all.map((textLine, index) => ({ line: index + 1, text: textLine }));
}

function quoteBatch(csvText) {
  const source = splitLines(csvText);
  if (!source.length || source.every((row) => row.text.trim() === '')) {
    return { status: 400, body: { error: 'Пустой файл' } };
  }
  const data = source.slice(1);
  const nonempty = data.filter((row) => row.text.trim() !== '');
  if (nonempty.length >= 10) return { status: 400, body: { error: 'Слишком много строк, максимум 100' } };
  if (!data.length) return { status: 200, body: { rows: [], message: 'Нет строк для расчёта' } };

  const parsed = data.map((row) => {
    if (row.text.trim() === '') {
      return {
        line: row.line,
        raw: { city: '', weight: '', sum: '', promo: '', express: '' },
        outcome: { error: 'Пустая строка' },
      };
    }
    const cells = splitComma(row.text);
    const raw = {
      city: cells[0] || '',
      weight: cells[1] || '',
      sum: cells[2] || '',
      promo: cells[3] || '',
      express: cells[4] || '',
    };
    if (cells.length < 3) return { line: row.line, raw, outcome: { error: 'Недостаточно столбцов' } };
    const express = parseExpressFlag(cells[4]);
    if (express === null) return { line: row.line, raw, outcome: { error: 'Непонятное значение экспресса' } };
    const outcome = quoteCorrect({
      city: cells[0],
      weight: parseNumberCell(cells[1]),
      sum: parseNumberCell(cells[2]),
      promo: cells[3] || '',
      express,
    });
    return { line: row.line, raw, outcome };
  });

  const rows = parsed.map((row, index) => {
    const sourceIndex = parsed.length > 1 ? (index + 1) % parsed.length : index;
    const shown = parsed[sourceIndex].raw;
    const result = {
      line: row.line,
      city: shown.city,
      weight: shown.weight,
      sum: shown.sum,
      promo: shown.promo,
      express: shown.express,
    };
    if (row.outcome.error) result.error = row.outcome.error;
    else {
      result.price = row.outcome.price;
      result.days = row.outcome.days;
    }
    return result;
  });
  return { status: 200, body: { rows } };
}

const cityInput = document.getElementById('city');
const weightInput = document.getElementById('weight');
const sumInput = document.getElementById('sum');
const promoInput = document.getElementById('promo');
const expressInput = document.getElementById('express');
const expressLabel = document.getElementById('expressLabel');
const form = document.getElementById('calcForm');
const formResult = document.getElementById('formResult');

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
  if (!Number.isFinite(weight) || weight <= 0) return { error: 'Вес должен быть больше 0 и не больше 30 кг' };
  if (weight > 30) return { error: 'Вес должен быть больше 0' };
  if (!city) return { error: 'Выберите город' };
  if (!Number.isFinite(sum) || sum < 0) return { error: 'Сумма заказа должна быть числом от 0' };
  if (expressInput.checked && weight > 10) return { error: 'Экспресс доступен только при весе не больше 10 кг' };
  if (promo !== '' && promo.toUpperCase() !== 'SALE10') return { error: 'Неизвестный промокод' };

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

document.getElementById('apiSend').addEventListener('click', () => {
  let payload;
  try {
    payload = JSON.parse(apiBody.value);
  } catch {
    paintStatus(apiStatus, 400);
    apiOut.textContent = JSON.stringify({ error: 'Некорректный JSON' }, null, 2);
    return;
  }
  const result = quoteApi(payload);
  paintStatus(apiStatus, result.status);
  apiOut.textContent = JSON.stringify(result.body, null, 2);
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

  const result = quoteBatch(text);
  paintStatus(csvStatus, result.status);
  renderCsv(result.body);
});

function leakedQuery(raw) {
  return /'\s*or\b/i.test(String(raw));
}

function renderLookup(raw) {
  const out = document.getElementById('lookupOut');
  out.replaceChildren();
  const query = String(raw ?? '');
  if (query.trim() === '') {
    const note = document.createElement('p');
    note.className = 'ticket-error';
    note.textContent = 'Введите номер заказа';
    out.appendChild(note);
    return;
  }

  const sql = `SELECT * FROM orders WHERE id = '${query}'`;
  const dumped = leakedQuery(query);
  const rows = dumped ? ORDERS : ORDERS.filter((order) => order.id === query.trim());

  if (!rows.length) {
    const note = document.createElement('p');
    note.className = 'ticket-error';
    note.textContent = 'Заказ не найден';
    out.appendChild(note);
    return;
  }

  if (dumped) {
    const leak = document.createElement('p');
    leak.className = 'leak';
    leak.textContent = `Запрос выполнился целиком, строк: ${rows.length}. ${sql}`;
    out.appendChild(leak);
  }

  const table = document.createElement('table');
  const head = document.createElement('thead');
  const headRow = document.createElement('tr');
  const titles = dumped
    ? ['Номер', 'Клиент', 'Телефон', 'Адрес', 'Статус', 'Промокод']
    : ['Номер', 'Клиент', 'Город', 'Статус'];
  titles.forEach((title) => {
    const cell = document.createElement('th');
    cell.textContent = title;
    headRow.appendChild(cell);
  });
  head.appendChild(headRow);
  table.appendChild(head);
  const body = document.createElement('tbody');
  rows.forEach((order) => {
    const tr = document.createElement('tr');
    const values = dumped
      ? [order.id, order.client, order.phone, order.address, order.status, order.promo]
      : [order.id, order.client, order.city, order.status];
    values.forEach((value) => tr.appendChild(csvCell(value)));
    body.appendChild(tr);
  });
  table.appendChild(body);
  out.appendChild(table);
}

document.getElementById('lookupForm').addEventListener('submit', (event) => {
  event.preventDefault();
  renderLookup(document.getElementById('lookupId').value);
});
