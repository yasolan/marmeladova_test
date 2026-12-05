// Калькулятор доставки. Учебный сервер без внешних зависимостей.
const http = require('http');
const fs = require('fs');
const path = require('path');

const PORT = Number(process.env.PORT) || 3000;
const ROOT = __dirname;
const MAX_BODY = 1_000_000;

const BASE = {
  moscow: { price: 300, days: 1, label: 'Москва' },
  spb: { price: 450, days: 2, label: 'Санкт-Петербург' },
  other: { price: 700, days: 5, label: 'Другой город' },
};

const FILES = {
  '/': { file: 'index.html', type: 'text/html; charset=utf-8' },
  '/index.html': { file: 'index.html', type: 'text/html; charset=utf-8' },
  '/styles.css': { file: 'styles.css', type: 'text/css; charset=utf-8' },
  '/app.js': { file: 'app.js', type: 'text/javascript; charset=utf-8' },
  '/answers': { file: 'answers.html', type: 'text/html; charset=utf-8' },
};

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
  if (!cityKey) {
    return { error: 'Укажите город: Москва, Санкт-Петербург или другой' };
  }
  if (!Number.isFinite(weight) || weight <= 0 || weight > 30) {
    return { error: 'Вес должен быть больше 0 и не больше 30 кг' };
  }
  if (!Number.isFinite(sum) || sum < 0) {
    return { error: 'Сумма заказа должна быть числом от 0' };
  }
  if (express && weight > 10) {
    return { error: 'Экспресс доступен только при весе не больше 10 кг' };
  }
  const promoNorm = String(promo ?? '').trim();
  if (promoNorm && promoNorm.toUpperCase() !== 'SALE10') {
    return { error: 'Неизвестный промокод' };
  }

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
  if (extra.length) {
    return { status: 400, body: { message: `unexpected field: ${extra[0]}` } };
  }
  if (typeof body.weight !== 'number') {
    return { status: 400, body: { message: 'weight must be number' } };
  }

  const weight = body.weight;
  const sum = body.sum === undefined || body.sum === null
    ? NaN
    : Number(String(body.sum).trim().replace(/\s/g, '').replace(',', '.'));
  const promo = String(body.promo ?? '').trim();

  let express = false;
  if (typeof body.express === 'boolean') {
    express = body.express;
  } else if (body.express == null || body.express === '') {
    express = false;
  } else if (typeof body.express === 'string') {
    const flag = body.express.trim().toLowerCase();
    if (['1', 'true', 'yes', 'да'].includes(flag)) express = true;
    else if (['0', 'false', 'no', 'нет'].includes(flag)) express = false;
    else return { status: 200, body: { message: 'Непонятное значение экспресса' } };
  } else if (body.express === 1) {
    express = true;
  } else if (body.express === 0) {
    express = false;
  } else {
    return { status: 200, body: { message: 'Непонятное значение экспресса' } };
  }

  const cityKey = normalizeCity(body.city);
  if (!cityKey) {
    return { status: 200, body: { message: 'Укажите город: Москва, Санкт-Петербург или другой' } };
  }
  if (!Number.isFinite(weight) || weight <= 0 || weight > 30) {
    return { status: 200, body: { message: 'Вес должен быть больше 0 и не больше 30 кг' } };
  }
  if (!Number.isFinite(sum) || sum < 0) {
    return { status: 200, body: { message: 'Сумма заказа должна быть числом от 0' } };
  }
  if (express && weight > 10) {
    return { status: 200, body: { message: 'Экспресс доступен только при весе не больше 10 кг' } };
  }
  if (promo && promo.toUpperCase() !== 'SALE10') {
    return { status: 500, body: { error: 'bad promo' } };
  }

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
        } else {
          quoted = false;
        }
      } else {
        current += ch;
      }
    } else if (ch === '"') {
      quoted = true;
    } else if (ch === ',') {
      cells.push(current.trim());
      current = '';
    } else {
      current += ch;
    }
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
  if (nonempty.length >= 10) {
    return { status: 400, body: { error: 'Слишком много строк, максимум 100' } };
  }
  if (!data.length) {
    return { status: 200, body: { rows: [], message: 'Нет строк для расчёта' } };
  }

  const parsed = data.map((row) => {
    if (row.text.trim() === '') {
      return {
        line: row.line,
        empty: true,
        raw: { city: '', weight: '', sum: '', promo: '', express: '' },
        outcome: { error: 'Пустая строка' },
      };
    }

    const cells = splitComma(row.text);
    if (cells.length < 3) {
      return {
        line: row.line,
        empty: false,
        raw: {
          city: cells[0] || '',
          weight: cells[1] || '',
          sum: cells[2] || '',
          promo: cells[3] || '',
          express: cells[4] || '',
        },
        outcome: { error: 'Недостаточно столбцов' },
      };
    }

    const express = parseExpressFlag(cells[4]);
    const raw = {
      city: cells[0],
      weight: cells[1],
      sum: cells[2],
      promo: cells[3] || '',
      express: cells[4] || '',
    };
    if (express === null) {
      return { line: row.line, empty: false, raw, outcome: { error: 'Непонятное значение экспресса' } };
    }

    const outcome = quoteCorrect({
      city: cells[0],
      weight: parseNumberCell(cells[1]),
      sum: parseNumberCell(cells[2]),
      promo: cells[3] || '',
      express,
    });
    return { line: row.line, empty: false, raw, outcome };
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

function extractMultipartCsv(buffer, contentType) {
  const match = /boundary=(?:"([^"]+)"|([^;\s]+))/i.exec(contentType || '');
  if (!match) return null;
  const boundary = match[1] || match[2];
  const raw = buffer.toString('utf8');
  const parts = raw.split(`--${boundary}`);
  for (const part of parts) {
    if (!part || part === '--' || part.startsWith('--')) continue;
    const headerEnd = part.indexOf('\r\n\r\n');
    if (headerEnd < 0) continue;
    const headers = part.slice(0, headerEnd);
    if (!/name="(?:file|csv)"/i.test(headers) && !/filename="/i.test(headers)) continue;
    let body = part.slice(headerEnd + 4);
    if (body.endsWith('\r\n')) body = body.slice(0, -2);
    return body;
  }
  return null;
}

function readBody(req) {
  return new Promise((resolve, reject) => {
    const chunks = [];
    let size = 0;
    req.on('data', (chunk) => {
      size += chunk.length;
      if (size > MAX_BODY) {
        reject(Object.assign(new Error('too large'), { statusCode: 413 }));
        req.destroy();
        return;
      }
      chunks.push(chunk);
    });
    req.on('end', () => resolve(Buffer.concat(chunks)));
    req.on('error', reject);
  });
}

function sendJson(res, status, body) {
  const payload = JSON.stringify(body);
  res.writeHead(status, {
    'Content-Type': 'application/json; charset=utf-8',
    'Content-Length': Buffer.byteLength(payload),
    'Cache-Control': 'no-store',
    'Access-Control-Allow-Origin': '*',
    'Access-Control-Allow-Headers': 'Content-Type',
    'Access-Control-Allow-Methods': 'GET, POST, OPTIONS',
  });
  res.end(payload);
}

function sendFile(res, spec) {
  const full = path.join(ROOT, spec.file);
  fs.readFile(full, (error, data) => {
    if (error) {
      sendJson(res, 404, { error: 'Страница не найдена' });
      return;
    }
    res.writeHead(200, {
      'Content-Type': spec.type,
      'Content-Length': data.length,
      'Cache-Control': 'no-store',
    });
    res.end(data);
  });
}

async function handleBatch(req, res) {
  let buffer;
  try {
    buffer = await readBody(req);
  } catch (error) {
    sendJson(res, error.statusCode || 400, { error: 'Слишком большой запрос' });
    return;
  }

  const type = String(req.headers['content-type'] || '').toLowerCase();
  let csv = null;
  if (type.includes('application/json')) {
    try {
      const body = JSON.parse(buffer.toString('utf8') || 'null');
      if (!body || typeof body.csv !== 'string') {
        sendJson(res, 400, { error: 'Ожидалось поле csv' });
        return;
      }
      csv = body.csv;
    } catch {
      sendJson(res, 400, { error: 'Некорректный JSON' });
      return;
    }
  } else if (type.includes('multipart/form-data')) {
    csv = extractMultipartCsv(buffer, req.headers['content-type']);
    if (csv == null) {
      sendJson(res, 400, { error: 'Не нашли CSV в теле запроса' });
      return;
    }
  } else {
    csv = buffer.toString('utf8');
  }

  const result = quoteBatch(csv);
  sendJson(res, result.status, result.body);
}

async function handleDelivery(req, res) {
  let buffer;
  try {
    buffer = await readBody(req);
  } catch (error) {
    sendJson(res, error.statusCode || 400, { error: 'Слишком большой запрос' });
    return;
  }

  let body;
  try {
    body = JSON.parse(buffer.toString('utf8') || 'null');
  } catch {
    sendJson(res, 400, { error: 'Некорректный JSON' });
    return;
  }
  const result = quoteApi(body);
  sendJson(res, result.status, result.body);
}

function createServer() {
  return http.createServer((req, res) => {
    const url = new URL(req.url || '/', 'http://localhost');
    if (req.method === 'OPTIONS') {
      res.writeHead(204, {
        'Access-Control-Allow-Origin': '*',
        'Access-Control-Allow-Headers': 'Content-Type',
        'Access-Control-Allow-Methods': 'GET, POST, OPTIONS',
      });
      res.end();
      return;
    }

    if (req.method === 'POST' && url.pathname === '/api/delivery') {
      handleDelivery(req, res);
      return;
    }
    if (req.method === 'POST' && url.pathname === '/api/delivery/batch') {
      handleBatch(req, res);
      return;
    }
    if (req.method === 'GET' || req.method === 'HEAD') {
      const spec = FILES[url.pathname];
      if (!spec) {
        sendJson(res, 404, { error: 'Страница не найдена' });
        return;
      }
      if (req.method === 'HEAD') {
        res.writeHead(200, { 'Content-Type': spec.type, 'Cache-Control': 'no-store' });
        res.end();
        return;
      }
      sendFile(res, spec);
      return;
    }
    sendJson(res, 405, { error: 'Метод не поддерживается' });
  });
}

function main() {
  const server = createServer();
  server.listen(PORT, '0.0.0.0', () => {
    console.log(`Калькулятор доставки: http://localhost:${PORT}`);
  });
}

module.exports = { quoteApi, quoteBatch, normalizeCity, createServer };

if (require.main === module) main();
