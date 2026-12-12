#!/usr/bin/env node
/**
 * DILIP FINANCE PRO — LOCAL GOOGLE APPS SCRIPT SIMULATOR SERVER
 * Runs FINANCE/Code.gs + FINANCE/Index.html locally on your PC before deploying to Google Sheets.
 *
 * Usage:
 *   node FINANCE/local_gas_server.js [--port 8787] [--clean] [--reset]
 */
const http = require('http');
const fs = require('fs');
const path = require('path');
const vm = require('vm');
const crypto = require('crypto');

const args = process.argv.slice(2);
const getArg = (flag, fb) => {
  const i = args.indexOf(flag);
  return i > -1 && args[i + 1] ? args[i + 1] : fb;
};
const PORT = Number(getArg('--port', '8787'));
const CLEAN_MODE = args.includes('--clean');
const RESET_DB = args.includes('--reset');

const FINANCE_DIR = __dirname;
const ROOT_DIR = path.join(FINANCE_DIR, '..');
const CODE_GS_PATH = path.join(ROOT_DIR, 'Code.gs');
const INDEX_HTML_PATH = path.join(ROOT_DIR, 'Index.html');
const LOANS_JSON_PATH = path.join(FINANCE_DIR, 'consolidated_loans.json');
const DB_PATH = path.join(FINANCE_DIR, CLEAN_MODE ? 'local_gas_clean_db.json' : 'local_gas_db.json');

if (RESET_DB && fs.existsSync(DB_PATH)) {
  fs.unlinkSync(DB_PATH);
  console.log('[LocalGAS] Reset database:', DB_PATH);
}

function createGasRuntime() {
  const sheets = new Map();
  const props = {};

  class MockRange {
    constructor(ws, r, c, nr, nc) {
      this.ws = ws; this.r = r; this.c = c; this.nr = nr; this.nc = nc;
    }
    getRow() { return this.r; }
    getColumn() { return this.c; }
    getValue() {
      const f = this.ws._formulas && this.ws._formulas[`${this.r},${this.c}`];
      if (f) return evalCellFormula(this.ws, this.r, this.c, f);
      const row = this.ws._rows[this.r - 1] || [];
      const val = row[this.c - 1] !== undefined ? row[this.c - 1] : '';
      if (typeof val === 'string' && val.startsWith('=')) {
        return evalCellFormula(this.ws, this.r, this.c, val);
      }
      return val;
    }
    getValues() {
      const out = [];
      for (let i = 0; i < this.nr; i++) {
        const rIdx = this.r + i;
        const row = this.ws._rows[rIdx - 1] || [];
        const slice = [];
        for (let j = 0; j < this.nc; j++) {
          const cIdx = this.c + j;
          const f = this.ws._formulas && this.ws._formulas[`${rIdx},${cIdx}`];
          if (f) {
            slice.push(evalCellFormula(this.ws, rIdx, cIdx, f));
          } else {
            const val = row[cIdx - 1] !== undefined ? row[cIdx - 1] : '';
            slice.push(typeof val === 'string' && val.startsWith('=') ? evalCellFormula(this.ws, rIdx, cIdx, val) : val);
          }
        }
        out.push(slice);
      }
      return out;
    }
    setValues(vals) {
      for (let i = 0; i < vals.length; i++) {
        while (this.ws._rows.length < this.r + i) this.ws._rows.push([]);
        const row = this.ws._rows[this.r - 1 + i];
        while (row.length < this.c - 1 + vals[i].length) row.push('');
        for (let j = 0; j < vals[i].length; j++) {
          const v = vals[i][j];
          const key = `${this.r + i},${this.c + j}`;
          if (typeof v === 'string' && v.startsWith('=')) {
            if (!this.ws._formulas) this.ws._formulas = {};
            this.ws._formulas[key] = v;
            row[this.c - 1 + j] = evalCellFormula(this.ws, this.r + i, this.c + j, v);
          } else {
            if (this.ws._formulas) delete this.ws._formulas[key];
            row[this.c - 1 + j] = v;
          }
        }
      }
      return this;
    }
    setValue(v) { return this.setValues([[v]]); }
    setFormula(f) {
      while (this.ws._rows.length < this.r) this.ws._rows.push([]);
      const row = this.ws._rows[this.r - 1];
      while (row.length < this.c) row.push('');
      if (!this.ws._formulas) this.ws._formulas = {};
      if (typeof f === 'string' && f.startsWith('=')) {
        this.ws._formulas[`${this.r},${this.c}`] = f;
        row[this.c - 1] = evalCellFormula(this.ws, this.r, this.c, f);
      } else {
        delete this.ws._formulas[`${this.r},${this.c}`];
        row[this.c - 1] = f;
      }
      return this;
    }
    getFormula() {
      return (this.ws._formulas && this.ws._formulas[`${this.r},${this.c}`]) || '';
    }
    setNote() { return this; }
    getNote() { return ''; }
    clearNote() { return this; }
    setNumberFormat() { return this; }
    setFontWeight() { return this; }
    setBackground() { return this; }
    setFontColor() { return this; }
  }

  class MockSheet {
    constructor(name, rows = [], formulas = {}) {
      this.name = name;
      this._rows = rows;
      this._formulas = formulas || {};
    }
    getName() { return this.name; }
    clear() { this._rows = []; this._formulas = {}; }
    getLastRow() { return this._rows.length; }
    getLastColumn() { return this._rows.reduce((m, r) => Math.max(m, r.length), 0); }
    getRange(r, c, nr = 1, nc = 1) { return new MockRange(this, r, c, nr, nc); }
    getDataRange() { return new MockRange(this, 1, 1, Math.max(1, this.getLastRow()), Math.max(1, this.getLastColumn())); }
    appendRow(arr) { this._rows.push([...arr]); }
    deleteRow(rowNum) {
      this._rows.splice(rowNum - 1, 1);
      if (this._formulas) {
        const nextFormulas = {};
        for (const [k, v] of Object.entries(this._formulas)) {
          const [rr, cc] = k.split(',').map(Number);
          if (rr < rowNum) nextFormulas[k] = v;
          else if (rr > rowNum) nextFormulas[`${rr - 1},${cc}`] = v;
        }
        this._formulas = nextFormulas;
      }
    }
    setFrozenRows() {}
    setFrozenColumns() {}
    autoResizeColumns() {}
  }

  function colLtrToIdx(ltr) {
    let n = 0;
    const s = ltr.toUpperCase();
    for (let i = 0; i < s.length; i++) n = n * 26 + (s.charCodeAt(i) - 64);
    return n;
  }

  function parseDateYmd(v) {
    if (v instanceof Date && !isNaN(v.getTime())) {
      return new Date(Date.UTC(v.getFullYear(), v.getMonth(), v.getDate()));
    }
    if (typeof v === 'string') {
      const m = v.trim().match(/^(\d{4})-(\d{2})-(\d{2})/);
      if (m) return new Date(Date.UTC(Number(m[1]), Number(m[2]) - 1, Number(m[3])));
    }
    return null;
  }

  function fmtDateUtc(d) {
    const y = d.getUTCFullYear();
    const m = String(d.getUTCMonth() + 1).padStart(2, '0');
    const day = String(d.getUTCDate()).padStart(2, '0');
    return `${y}-${m}-${day}`;
  }

  function toNum(v) {
    if (typeof v === 'number') return isNaN(v) ? 0 : v;
    if (typeof v === 'boolean') return v ? 1 : 0;
    if (v === '' || v === null || v === undefined) return 0;
    const n = Number(v);
    return isNaN(n) ? 0 : n;
  }

  function evalCellFormula(ws, rowNum, colNum, formula, visited = new Set()) {
    const cellKey = `${ws.name}!${rowNum},${colNum}`;
    if (visited.has(cellKey)) return 0;
    visited.add(cellKey);
    try {
      const expr = String(formula).trim().replace(/^=/, '');
      const val = evalExpr(ws, expr, visited);
      return val;
    } catch (_e) {
      return '';
    } finally {
      visited.delete(cellKey);
    }
  }

  function readCellRef(ws, refStr, visited) {
    let targetWs = ws;
    let cellPart = refStr.trim();
    const bangIdx = cellPart.indexOf('!');
    if (bangIdx !== -1) {
      const sheetName = cellPart.slice(0, bangIdx).replace(/^'|'$/g, '');
      targetWs = sheets.get(sheetName) || null;
      cellPart = cellPart.slice(bangIdx + 1);
    }
    if (!targetWs) return '';
    const m = cellPart.match(/^\$?([A-Za-z]+)\$?(\d+)$/);
    if (!m) return '';
    const c = colLtrToIdx(m[1]);
    const r = Number(m[2]);
    const f = targetWs._formulas && targetWs._formulas[`${r},${c}`];
    if (f) return evalCellFormula(targetWs, r, c, f, visited);
    const row = targetWs._rows[r - 1] || [];
    const val = row[c - 1] !== undefined ? row[c - 1] : '';
    if (typeof val === 'string' && val.startsWith('=')) {
      return evalCellFormula(targetWs, r, c, val, visited);
    }
    return val;
  }

  function readRangeRef(ws, rangeStr, visited) {
    let targetWs = ws;
    let part = rangeStr.trim();
    const bangIdx = part.indexOf('!');
    if (bangIdx !== -1) {
      const sheetName = part.slice(0, bangIdx).replace(/^'|'$/g, '');
      targetWs = sheets.get(sheetName) || null;
      part = part.slice(bangIdx + 1);
    }
    if (!targetWs) return [];
    const [startStr, endStr] = part.split(':');
    const colOnlyStart = startStr.match(/^\$?([A-Za-z]+)$/);
    const colOnlyEnd = endStr && endStr.match(/^\$?([A-Za-z]+)$/);
    let r1, c1, r2, c2;
    if (colOnlyStart && colOnlyEnd) {
      c1 = colLtrToIdx(colOnlyStart[1]);
      c2 = colLtrToIdx(colOnlyEnd[1]);
      r1 = 1;
      r2 = Math.max(1, targetWs.getLastRow());
    } else {
      const m1 = startStr.match(/^\$?([A-Za-z]+)\$?(\d+)$/);
      const m2 = endStr ? endStr.match(/^\$?([A-Za-z]+)\$?(\d+)$/) : m1;
      if (!m1 || !m2) return [];
      c1 = colLtrToIdx(m1[1]); r1 = Number(m1[2]);
      c2 = colLtrToIdx(m2[1]); r2 = Number(m2[2]);
      r2 = Math.min(r2, Math.max(r1, targetWs.getLastRow()));
    }
    const grid = [];
    for (let r = r1; r <= r2; r++) {
      const rowArr = [];
      const rawRow = targetWs._rows[r - 1] || [];
      for (let c = c1; c <= c2; c++) {
        const f = targetWs._formulas && targetWs._formulas[`${r},${c}`];
        if (f) {
          rowArr.push(evalCellFormula(targetWs, r, c, f, visited));
        } else {
          const val = rawRow[c - 1] !== undefined ? rawRow[c - 1] : '';
          rowArr.push(typeof val === 'string' && val.startsWith('=') ? evalCellFormula(targetWs, r, c, val, visited) : val);
        }
      }
      grid.push(rowArr);
    }
    return grid;
  }

  function matchCriteria(val, crit) {
    if (typeof crit === 'string') {
      const m = crit.match(/^(<=|>=|<>|<|>|=)(.*)$/);
      if (m) {
        const op = m[1], rhsRaw = m[2];
        const rhsNum = Number(rhsRaw);
        const valNum = Number(val);
        const bothNum = rhsRaw !== '' && !isNaN(rhsNum) && val !== '' && !isNaN(valNum);
        if (op === '>') return bothNum ? valNum > rhsNum : String(val) > rhsRaw;
        if (op === '<') return bothNum ? valNum < rhsNum : String(val) < rhsRaw;
        if (op === '>=') return bothNum ? valNum >= rhsNum : String(val) >= rhsRaw;
        if (op === '<=') return bothNum ? valNum <= rhsNum : String(val) <= rhsRaw;
        if (op === '<>') return bothNum ? valNum !== rhsNum : String(val).toUpperCase() !== rhsRaw.toUpperCase();
        if (op === '=') return bothNum ? valNum === rhsNum : String(val).toUpperCase() === rhsRaw.toUpperCase();
      }
      if (crit.includes('*')) {
        const re = new RegExp('^' + crit.replace(/[.+?^${}()|[\]\\]/g, '\\$&').replace(/\*/g, '.*') + '$', 'i');
        return re.test(String(val));
      }
      return String(val).trim().toUpperCase() === crit.trim().toUpperCase();
    }
    if (typeof crit === 'number') return Number(val) === crit && val !== '';
    return val === crit;
  }

  function tokenizeFormula(expr) {
    const tokens = [];
    let i = 0;
    while (i < expr.length) {
      const ch = expr[i];
      if (/\s/.test(ch)) { i++; continue; }
      if (ch === '"') {
        let j = i + 1, s = '';
        while (j < expr.length) {
          if (expr[j] === '"' && expr[j + 1] === '"') { s += '"'; j += 2; }
          else if (expr[j] === '"') { j++; break; }
          else { s += expr[j++]; }
        }
        tokens.push({ type: 'STR', val: s });
        i = j; continue;
      }
      if (/[0-9.]/.test(ch) && (ch !== '.' || /[0-9]/.test(expr[i + 1] || ''))) {
        let j = i;
        while (j < expr.length && /[0-9.]/.test(expr[j])) j++;
        tokens.push({ type: 'NUM', val: Number(expr.slice(i, j)) });
        i = j; continue;
      }
      const two = expr.slice(i, i + 2);
      if (two === '<>' || two === '<=' || two === '>=') {
        tokens.push({ type: 'OP', val: two }); i += 2; continue;
      }
      if ('+-*/=<>(),&'.includes(ch)) {
        tokens.push({ type: ch === '(' || ch === ')' || ch === ',' ? ch : 'OP', val: ch });
        i++; continue;
      }
      // Identifier, sheet!range, or cell ref
      let j = i;
      while (j < expr.length && /[A-Za-z0-9_$!:'-]/.test(expr[j])) {
        if (expr[j] === '-' && !expr.slice(i, j).includes("'")) break;
        j++;
      }
      const word = expr.slice(i, j);
      if (word.toUpperCase() === 'TRUE' || word.toUpperCase() === 'FALSE') {
        tokens.push({ type: 'BOOL', val: word.toUpperCase() === 'TRUE' });
      } else {
        tokens.push({ type: 'IDENT', val: word });
      }
      i = j;
    }
    return tokens;
  }

  function evalExpr(ws, expr, visited) {
    const tokens = tokenizeFormula(expr);
    let pos = 0;
    const peek = () => tokens[pos];
    const consume = () => tokens[pos++];

    function parseComparison() {
      let left = parseConcat();
      while (peek() && peek().type === 'OP' && ['=', '<>', '<', '>', '<=', '>='].includes(peek().val)) {
        const op = consume().val;
        const right = parseConcat();
        const lStr = left === null || left === undefined ? '' : String(left);
        const rStr = right === null || right === undefined ? '' : String(right);
        const lNum = Number(left), rNum = Number(right);
        const bothNum = left !== '' && right !== '' && !isNaN(lNum) && !isNaN(rNum) && typeof left !== 'boolean' && typeof right !== 'boolean';
        if (op === '=') left = bothNum ? lNum === rNum : lStr.toUpperCase() === rStr.toUpperCase();
        else if (op === '<>') left = bothNum ? lNum !== rNum : lStr.toUpperCase() !== rStr.toUpperCase();
        else if (op === '<') left = bothNum ? lNum < rNum : lStr < rStr;
        else if (op === '>') left = bothNum ? lNum > rNum : lStr > rStr;
        else if (op === '<=') left = bothNum ? lNum <= rNum : lStr <= rStr;
        else if (op === '>=') left = bothNum ? lNum >= rNum : lStr >= rStr;
      }
      return left;
    }

    function parseConcat() {
      let left = parseAddSub();
      while (peek() && peek().type === 'OP' && peek().val === '&') {
        consume();
        const right = parseAddSub();
        left = String(left ?? '') + String(right ?? '');
      }
      return left;
    }

    function parseAddSub() {
      let left = parseMulDiv();
      while (peek() && peek().type === 'OP' && (peek().val === '+' || peek().val === '-')) {
        const op = consume().val;
        const right = parseMulDiv();
        const dl = parseDateYmd(left);
        const dr = parseDateYmd(right);
        if (op === '+' && dl && typeof right === 'number') {
          const nd = new Date(dl.getTime() + Math.round(right) * 86400000);
          left = fmtDateUtc(nd);
        } else if (op === '-' && dl && dr) {
          left = Math.round((dl.getTime() - dr.getTime()) / 86400000);
        } else if (op === '-' && dl && typeof right === 'number') {
          const nd = new Date(dl.getTime() - Math.round(right) * 86400000);
          left = fmtDateUtc(nd);
        } else {
          left = op === '+' ? toNum(left) + toNum(right) : toNum(left) - toNum(right);
        }
      }
      return left;
    }

    function parseMulDiv() {
      let left = parseUnary();
      while (peek() && peek().type === 'OP' && (peek().val === '*' || peek().val === '/')) {
        const op = consume().val;
        const right = parseUnary();
        left = op === '*' ? toNum(left) * toNum(right) : (toNum(right) === 0 ? 0 : toNum(left) / toNum(right));
      }
      return left;
    }

    function parseUnary() {
      if (peek() && peek().type === 'OP' && (peek().val === '-' || peek().val === '+')) {
        const op = consume().val;
        const v = parseUnary();
        return op === '-' ? -toNum(v) : toNum(v);
      }
      return parsePrimary();
    }

    function parseArgRawRange() {
      // If next token is a range (contains ':' or is IDENT followed by ':' IDENT), return its 2D array without collapsing
      if (peek() && peek().type === 'IDENT' && peek().val.includes(':')) {
        return readRangeRef(ws, consume().val, visited);
      }
      return null;
    }

    function parseArgs(lazy = false) {
      const args = [];
      if (peek() && peek().type === ')') { consume(); return args; }
      while (pos < tokens.length) {
        if (lazy) {
          // Collect token slice for lazy evaluation (e.g. IF, IFERROR)
          let depth = 0;
          const startPos = pos;
          while (pos < tokens.length) {
            const t = peek();
            if (t.type === '(') depth++;
            else if (t.type === ')') {
              if (depth === 0) break;
              depth--;
            } else if (t.type === ',' && depth === 0) break;
            pos++;
          }
          args.push(tokens.slice(startPos, pos));
        } else {
          const rng = parseArgRawRange();
          if (rng !== null) args.push({ __isRange: true, grid: rng });
          else args.push(parseComparison());
        }
        if (peek() && peek().type === ',') { consume(); continue; }
        if (peek() && peek().type === ')') { consume(); break; }
        break;
      }
      return args;
    }

    function evalSubTokens(subTokens) {
      if (!subTokens || subTokens.length === 0) return '';
      const savedTokens = tokens.slice();
      const savedPos = pos;
      tokens.length = 0;
      tokens.push(...subTokens);
      pos = 0;
      const res = parseComparison();
      tokens.length = 0;
      tokens.push(...savedTokens);
      pos = savedPos;
      return res;
    }

    function flattenArg(a) {
      if (a && a.__isRange) return a.grid.flat();
      return [a];
    }

    function parsePrimary() {
      const t = peek();
      if (!t) return '';
      if (t.type === 'NUM' || t.type === 'STR' || t.type === 'BOOL') { consume(); return t.val; }
      if (t.type === '(') {
        consume();
        const v = parseComparison();
        if (peek() && peek().type === ')') consume();
        return v;
      }
      if (t.type === 'IDENT') {
        const name = consume().val;
        if (peek() && peek().type === '(') {
          consume();
          const fn = name.toUpperCase();
          if (fn === 'IF') {
            const rawArgs = parseArgs(true);
            const cond = evalSubTokens(rawArgs[0]);
            return cond ? evalSubTokens(rawArgs[1]) : (rawArgs[2] ? evalSubTokens(rawArgs[2]) : false);
          }
          if (fn === 'IFERROR') {
            const rawArgs = parseArgs(true);
            try {
              const v = evalSubTokens(rawArgs[0]);
              if (v === '#N/A' || v === '#VALUE!' || v === '#ERROR!' || (typeof v === 'number' && isNaN(v))) {
                return rawArgs[1] ? evalSubTokens(rawArgs[1]) : '';
              }
              return v;
            } catch (_e) {
              return rawArgs[1] ? evalSubTokens(rawArgs[1]) : '';
            }
          }
          const args = parseArgs(false);
          const fnTable = {
            TODAY: () => formatGasDate(new Date(), 'Asia/Kolkata', 'yyyy-MM-dd'),
            OR: () => args.some(Boolean),
            AND: () => args.every(Boolean),
            NOT: () => !Boolean(args[0]),
            ROUND: () => { const f = Math.pow(10, Math.round(toNum(args[1] || 0))); return Math.round(toNum(args[0]) * f) / f; },
            POWER: () => Math.pow(toNum(args[0]), toNum(args[1])),
            VALUE: () => toNum(args[0]),
            ABS: () => Math.abs(toNum(args[0])),
            FLOOR: () => Math.floor(toNum(args[0])),
            CEIL: () => Math.ceil(toNum(args[0])),
            CEILING: () => Math.ceil(toNum(args[0])),
            SQRT: () => Math.sqrt(Math.max(0, toNum(args[0]))),
            MAX: () => { const v = args.flatMap(flattenArg).map(toNum); return v.length ? Math.max(...v) : 0; },
            MIN: () => { const v = args.flatMap(flattenArg).map(toNum); return v.length ? Math.min(...v) : 0; },
            AVERAGE: () => { const v = args.flatMap(flattenArg).filter(x => x !== '' && x !== null && x !== undefined && !isNaN(Number(x))).map(Number); return v.length ? v.reduce((a, b) => a + b, 0) / v.length : 0; },
            SUM: () => args.flatMap(flattenArg).reduce((acc, v) => acc + (typeof v === 'number' ? v : (!isNaN(Number(v)) && v !== '' ? Number(v) : 0)), 0),
            COUNTA: () => args.flatMap(flattenArg).filter(v => v !== '' && v !== null && v !== undefined).length,
            COUNTIF: () => flattenArg(args[0]).filter(v => matchCriteria(v, args[1])).length,
            COUNTIFS: () => {
              const pairs = []; for (let i = 0; i + 1 < args.length; i += 2) pairs.push([flattenArg(args[i]), args[i + 1]]);
              if (!pairs.length) return 0;
              let cnt = 0; for (let idx = 0; idx < pairs[0][0].length; idx++) if (pairs.every(([arr, c]) => matchCriteria(arr[idx], c))) cnt++;
              return cnt;
            },
            SUMIF: () => {
              const cArr = flattenArg(args[0]), sArr = args[2] ? flattenArg(args[2]) : cArr;
              return cArr.reduce((t, v, idx) => t + (matchCriteria(v, args[1]) ? toNum(sArr[idx]) : 0), 0);
            },
            SUMIFS: () => {
              const sArr = flattenArg(args[0]), pairs = [];
              for (let i = 1; i + 1 < args.length; i += 2) pairs.push([flattenArg(args[i]), args[i + 1]]);
              return sArr.reduce((t, v, idx) => t + (pairs.every(([arr, c]) => matchCriteria(arr[idx], c)) ? toNum(v) : 0), 0);
            },
            MATCH: () => {
              const lookup = args[0], arr = flattenArg(args[1]);
              for (let idx = 0; idx < arr.length; idx++) {
                const a = arr[idx];
                if (a !== '' && lookup !== '' && !isNaN(Number(a)) && !isNaN(Number(lookup))) { if (Number(a) === Number(lookup)) return idx + 1; }
                else if (String(a).trim().toUpperCase() === String(lookup).trim().toUpperCase()) return idx + 1;
              }
              return '#N/A';
            },
            INDEX: () => {
              const grid = args[0] && args[0].__isRange ? args[0].grid : [[args[0]]];
              const rIdx = Math.round(toNum(args[1])) - 1, cIdx = args[2] !== undefined ? Math.round(toNum(args[2])) - 1 : 0;
              return (rIdx >= 0 && rIdx < grid.length && cIdx >= 0 && cIdx < (grid[rIdx] || []).length) ? grid[rIdx][cIdx] : '#N/A';
            }
          };
          return fnTable[fn] ? fnTable[fn]() : '';
        }
        if (name.includes(':')) return readRangeRef(ws, name, visited);
        return readCellRef(ws, name, visited);
      }
      return '';
    }

    return parseComparison();
  }

  const mockSS = {
    getId: () => 'LOCAL_SIM_SS',
    getName: () => 'Dilip Finance Pro (Local Simulator)',
    getUrl: () => `http://localhost:${PORT}/_gas_status`,
    getSheets: () => Array.from(sheets.values()),
    getSheetByName: (n) => sheets.get(n) || null,
    insertSheet: (n) => { const s = new MockSheet(n); sheets.set(n, s); return s; }
  };

  function formatGasDate(d, _tz, fmt) {
    const dt = d instanceof Date ? d : new Date(d);
    if (isNaN(dt.getTime())) return '';
    const pad = (n) => String(n).padStart(2, '0');
    const y = dt.getFullYear(), m = pad(dt.getMonth() + 1), day = pad(dt.getDate());
    const hh = pad(dt.getHours()), mm = pad(dt.getMinutes()), ss = pad(dt.getSeconds());
    if (fmt === 'yyyy-MM-dd') return `${y}-${m}-${day}`;
    if (fmt === 'yyyy-MM-dd HH:mm:ss') return `${y}-${m}-${day} ${hh}:${mm}:${ss}`;
    if (fmt === 'yyyy-MM') return `${y}-${m}`;
    return `${y}-${m}-${day} ${hh}:${mm}:${ss}`;
  }

  const sandbox = {
    console, Date, Math, Number, String, Boolean, Array, Object, Set, Map, JSON, RegExp, Error, parseInt, parseFloat, isNaN,
    Logger: { log: (...a) => console.log('[GAS]', ...a) },
    Session: {
      getActiveUser: () => ({ getEmail: () => 'local-tester@localhost' }),
      getScriptTimeZone: () => 'Asia/Kolkata'
    },
    SpreadsheetApp: {
      getActiveSpreadsheet: () => mockSS,
      openById: () => mockSS,
      create: () => mockSS,
      getUi: () => ({
        createMenu: () => ({ addItem() { return this; }, addSeparator() { return this; }, addToUi() {} }),
        alert: () => {},
        showModalDialog: () => {}
      })
    },
    LockService: { getScriptLock: () => ({ tryLock: () => true, releaseLock: () => {} }) },
    CacheService: { getScriptCache: () => ({ get: () => null, put: () => {}, remove: () => {} }) },
    PropertiesService: {
      getScriptProperties: () => ({
        getProperty: (k) => (k in props ? props[k] : null),
        setProperty: (k, v) => { props[k] = String(v); }
      })
    },
    DriveApp: {
      getFoldersByName: () => ({ hasNext: () => false }),
      createFolder: () => ({
        createFile: (n) => ({
          getUrl: () => `http://localhost:${PORT}/mock-drive/${encodeURIComponent(n || 'file')}`,
          setSharing: () => {}
        })
      }),
      Access: { ANYONE_WITH_LINK: 'ANYONE' },
      Permission: { VIEW: 'VIEW' }
    },
    Utilities: {
      formatDate: formatGasDate,
      getUuid: () => crypto.randomUUID(),
      computeDigest: (_alg, s) => Array.from(crypto.createHash('sha256').update(String(s)).digest()),
      DigestAlgorithm: { SHA_256: 'SHA256' },
      base64Decode: (s) => Buffer.from(s, 'base64'),
      newBlob: (b, m, n) => ({ b, m, n })
    },
    MimeType: { PLAIN_TEXT: 'text/plain' },
    ContentService: {
      createTextOutput: (txt) => ({
        setMimeType: () => ({ getContent: () => txt })
      }),
      MimeType: { JSON: 'application/json' }
    },
    HtmlService: {
      createHtmlOutputFromFile: () => ({
        setTitle() { return this; },
        addMetaTag() { return this; },
        setXFrameOptionsMode() { return this; },
        getContent: () => fs.readFileSync(INDEX_HTML_PATH, 'utf8')
      }),
      createTemplateFromFile: () => ({
        evaluate: () => ({
          setTitle() { return this; },
          addMetaTag() { return this; },
          setXFrameOptionsMode() { return this; },
          getContent: () => fs.readFileSync(INDEX_HTML_PATH, 'utf8')
        })
      }),
      XFrameOptionsMode: { ALLOWALL: 'ALLOWALL' }
    }
  };

  vm.createContext(sandbox);
  vm.runInContext(fs.readFileSync(CODE_GS_PATH, 'utf8'), sandbox, { filename: 'Code.gs' });

  function saveDb() {
    const dump = { saved_at: new Date().toISOString(), props, sheets: {}, formulas: {} };
    for (const [name, ws] of sheets.entries()) {
      dump.sheets[name] = ws._rows;
      if (ws._formulas && Object.keys(ws._formulas).length > 0) {
        dump.formulas[name] = ws._formulas;
      }
    }
    fs.writeFileSync(DB_PATH, JSON.stringify(dump));
  }

  function loadOrSeedDb() {
    if (fs.existsSync(DB_PATH)) {
      const saved = JSON.parse(fs.readFileSync(DB_PATH, 'utf8'));
      Object.assign(props, saved.props || {});
      const savedFormulas = saved.formulas || {};
      for (const [name, rows] of Object.entries(saved.sheets || {})) {
        sheets.set(name, new MockSheet(name, rows, savedFormulas[name] || {}));
      }
      console.log(`[LocalGAS] Restored ${sheets.size} sheets from ${path.basename(DB_PATH)}`);
      return;
    }
    sandbox.apiDispatch('ping', {});
    if (!CLEAN_MODE && fs.existsSync(LOANS_JSON_PATH)) {
      const raw = JSON.parse(fs.readFileSync(LOANS_JSON_PATH, 'utf8'));
      const loans = raw.all_loans || [];
      const cfg = vm.runInContext('CONFIG', sandbox);
      const mainWs = sandbox.getOrCreateSheet(mockSS, cfg.SHEET_MAIN);
      const docWs = sandbox.getOrCreateSheet(mockSS, cfg.SHEET_DOC);
      const seenClients = new Map();
      let cid = 1;
      loans.forEach((l, idx) => {
        const name = String(l.name || '').trim().toUpperCase();
        if (!name) return;
        if (!seenClients.has(name)) {
          seenClients.set(name, cid);
          docWs.appendRow([
            String(l.sr || idx + 1), name, String(l.phone1 || ''), String(l.phone2 || ''), '', '',
            '', '', `Line ${l.line || 'A'}`, '', String(l.line || 'A'), `F-${l.sr || idx + 1}`,
            '', '', 5, '', '', cid, 'default'
          ]);
          cid++;
        }
        const given = Number(l.given || 0);
        const rate = Number(l.rate || 10);
        const months = Number(l.months || 2);
        const tDays = Math.max(1, Math.round(months * 30));
        const stype = String(l.type || 'D').toUpperCase();
        const ltype = stype === 'M' ? 'MONTHLY_INTEREST' : 'DAILY';
        const fin = sandbox.calculateFinancials(given, rate, months, 'FIXED', tDays, ltype);
        const totalRep = Number(fin.total_repayable ?? fin.totalRepayable ?? 0);
        const prior = Number(l.prior_received || 0) + Number(l.daily_received || 0);
        const bal = Math.max(0, totalRep - prior);
        const openDt = String(l.open || '');
        const closeDt = bal <= 0 ? (openDt || sandbox.todayYmd()) : '';
        mainWs.appendRow([
          String(l.sr || idx + 1), name, String(l.phone1 || ''), String(l.phone2 || ''),
          String(l.line || 'A'), stype, String(l.category || 'R'),
          String(l.agent || 'DILIP').toUpperCase(), given, rate, months, openDt,
          totalRep, prior, 0, prior, bal, '', 0, bal <= 0 ? 'Closed' : 'Live',
          idx + 1, seenClients.get(name), `LN-${l.sr || idx + 1}`, ltype, 'FIXED',
          tDays, 0, closeDt, 0, bal <= 0 ? 'Historical Settlement' : '', '', 'default'
        ]);
      });
      const seedTable = (key, items, fn) => {
        const ws = sandbox.getOrCreateSheet(mockSS, key);
        (items || []).forEach(it => ws._rows.push(fn(it)));
      };
      seedTable(cfg.SHEET_COLLECTIONS, raw.collections, c => [c.id, c.loan_id, `LN-${c.loan_id}`, '', c.date || '', Number(c.amount || 0), c.entry_type || 'PAYMENT', c.payment_method || 'CASH', c.notes || '', 'DILIP', 'default', '']);
      seedTable(cfg.SHEET_EXPENSE, raw.expenses, e => [e.id, e.date || '', e.category || 'OPERATIONS', e.description || '', Number(e.amount || 0), e.payment_method || 'CASH', e.recorded_by || 'DILIP', 'default', e.created_at || '']);
      seedTable(cfg.SHEET_INVESTMENTS, raw.investments, i => [i.id, i.title || '', i.category || 'Asset', i.asset_type || 'ASSET', Number(i.principal || 0), Number(i.expected_rate || 0), Number(i.current_value || i.principal || 0), i.start_date || '', i.maturity_date || '', i.dob || '', i.status || 'ACTIVE', i.notes || '', 'default', i.created_at || '']);
      seedTable(cfg.SHEET_INVESTORS, raw.investors, v => [v.id, v.name || '', v.phone || '', v.dob || '', Number(v.principal || 0), Number(v.rate_pct || 0), Number(v.interest_amount || 0), v.start_date || '', v.end_date || '', Number(v.tenure_months || 12), v.status || 'ACTIVE', v.notes || '', 'default', v.created_at || '']);
      seedTable(cfg.SHEET_INVESTOR_PAYOUTS, raw.investor_payouts, p => [p.id, p.investor_id, p.investor_name || '', p.payout_date || '', p.payout_type || 'INTEREST', Number(p.amount || 0), p.notes || '', p.recorded_by || 'DILIP', 'default', p.created_at || '']);
      seedTable(cfg.SHEET_VC_GROUPS, raw.vc_groups, g => [g.id, g.code || '', g.title || '', g.status || 'LIVE', Number(g.monthly_commitment || 0), Number(g.total_slots || 0), g.notes || '', 'default', g.created_at || '']);
      seedTable(cfg.SHEET_VC_ENTRIES, raw.vc_entries, e => [e.id, e.vc_group_id, e.slot_no ?? '', e.vc_date || '', e.paid_on || '', Number(e.amount || 0), Number(e.partner_share || 0), e.entry_type || 'INSTALLMENT', e.status || 'PAID', e.notes || '', 'default', e.created_at || '']);
      console.log(`[LocalGAS] Seeded ${loans.length} loans, ${seenClients.size} clients, ${(raw.collections || []).length} collections, ${(raw.expenses || []).length} expenses, ${(raw.investments || []).length} investments, ${(raw.vc_groups || []).length} vc_groups.`);
    } else {
      console.log('[LocalGAS] Initialized clean empty Sheet DB (0 loans).');
    }
    saveDb();
  }

  loadOrSeedDb();
  return { sandbox, sheets, saveDb };
}

const runtime = createGasRuntime();

const GAS_SHIM = `<script>
(function(){
  if (window.google && window.google.script && window.google.script.run) return;
  function makeRunner(onOk, onErr) {
    return new Proxy({}, {
      get: function(_t, prop) {
        if (prop === 'withSuccessHandler') return function(fn){ return makeRunner(fn, onErr); };
        if (prop === 'withFailureHandler') return function(fn){ return makeRunner(onOk, fn); };
        return function() {
          var args = Array.prototype.slice.call(arguments);
          fetch('/_gas_rpc', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ fn: String(prop), args: args })
          }).then(function(r){ return r.json(); }).then(function(res){
            if (res && res.__gasError) { if (onErr) onErr(new Error(res.__gasError)); }
            else { if (onOk) onOk(res); }
          }).catch(function(e){ if (onErr) onErr(e); });
        };
      }
    });
  }
  window.google = { script: { run: makeRunner(null, null) } };
})();
</script>`;

function sendJson(res, status, obj) {
  res.writeHead(status, { 'Content-Type': 'application/json; charset=utf-8' });
  res.end(JSON.stringify(obj));
}

function readBody(req) {
  return new Promise((resolve, reject) => {
    let body = '';
    req.on('data', (chunk) => { body += chunk; if (body.length > 25e6) reject(new Error('Body too large')); });
    req.on('end', () => resolve(body));
    req.on('error', reject);
  });
}

const MUTATING_ACTIONS = new Set([
  'create_loan', 'save_loan', 'update_loan', 'extend_tenure', 'extend_loan_tenure',
  'close_loan', 'close_loan_from_cell', 'reopen_loan', 'delete_loan', 'save_loan_contacts',
  'add_payment', 'record_payment', 'update_payment', 'delete_payment',
  'save_daily_cell', 'sync_daily_sheet', 'save_cell_note', 'delete_cell_note',
  'save_client', 'create_client', 'update_client', 'update_client_phones',
  'set_primary_phone', 'update_client_dob', 'delete_client',
  'upload_client_photo', 'delete_client_photo', 'save_client_location',
  'delete_client_location', 'upload_client_document', 'upload_loan_document',
  'delete_client_document', 'delete_document', 'save_call_log',
  'add_expense', 'save_expense', 'update_expense', 'delete_expense', 'derive_all_expenses',
  'add_vc_group', 'update_vc_group', 'save_vc_group', 'delete_vc_group',
  'add_vc_entry', 'update_vc_entry', 'save_vc_entry', 'delete_vc_entry',
  'add_other_income', 'save_other_income', 'update_other_income', 'delete_other_income',
  'save_cash_drawer', 'save_starting_cash', 'set_starting_balance', 'set_team_starting_balance',
  'add_investor', 'save_investor', 'update_investor', 'delete_investor',
  'update_investor_dob', 'toggle_investor', 'toggle_investor_status',
  'add_investor_payout', 'save_investor_payout', 'delete_investor_payout',
  'add_investment', 'save_investment', 'update_investment', 'delete_investment',
  'add_agent', 'save_agent', 'update_agent', 'edit_agent', 'delete_agent',
  'create_team', 'rename_team', 'delete_team', 'switch_team',
  'create_user', 'change_my_password', 'change_password',
  'admin_reset_password', 'admin_update_user_role',
  'save_settings', 'save_app_settings', 'save_loan_policies', 'toggle_theme',
  'setup_workbook', 'ensure_workbook_sheets',
  'upload_branding_asset', 'remove_branding_asset', 'trigger_gdrive_backup',
  'save_index_targets', 'delete_index_target', 'rebuild_formulas',
  'import_workbook', 'import_excel_workbook', 'import_workbook_json',
  'reset_team_data', 'reset_app_data', 'resetAllData',
  'createLoan', 'closeLoan', 'recordDailyCollection', 'addExpense'
]);

const server = http.createServer(async (req, res) => {
  const urlObj = new URL(req.url, `http://localhost:${PORT}`);
  const pathname = urlObj.pathname;

  try {
    if (req.method === 'GET' && pathname === '/favicon.ico') {
      res.writeHead(204);
      res.end();
      return;
    }

    if (req.method === 'GET' && (pathname === '/' || pathname === '/Index.html')) {
      let html = fs.readFileSync(INDEX_HTML_PATH, 'utf8');
      if (CLEAN_MODE) html = html.replace(/const SEED_LOANS = \[[\s\S]*?\];/, 'const SEED_LOANS = [];');
      html = html.replace('</head>', GAS_SHIM + '\n</head>');
      res.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8' });
      res.end(html);
      return;
    }

    if (req.method === 'GET' && pathname === '/_gas_status') {
      const summary = {};
      for (const [k, ws] of runtime.sheets.entries()) summary[k] = Math.max(0, ws._rows.length - 1);
      sendJson(res, 200, { status: 'running', port: PORT, clean_mode: CLEAN_MODE, db_file: path.basename(DB_PATH), sheets: summary });
      return;
    }

    if (req.method === 'POST' && pathname === '/_gas_rpc') {
      const raw = await readBody(req);
      const { fn, args: fnArgs } = JSON.parse(raw || '{}');
      if (typeof runtime.sandbox[fn] !== 'function') {
        sendJson(res, 404, { __gasError: `Unknown Apps Script function: ${fn}` });
        return;
      }
      const result = runtime.sandbox[fn](...(fnArgs || []));
      if (fn === 'apiDispatch' && fnArgs && MUTATING_ACTIONS.has(fnArgs[0])) {
        runtime.saveDb();
      }
      sendJson(res, 200, result === undefined ? null : result);
      return;
    }

    if (pathname === '/exec') {
      if (req.method === 'GET') {
        const params = Object.fromEntries(urlObj.searchParams.entries());
        const out = runtime.sandbox.doGet({ parameter: params });
        res.writeHead(200, { 'Content-Type': 'application/json; charset=utf-8' });
        res.end(out.getContent ? out.getContent() : JSON.stringify(out));
        return;
      }
      if (req.method === 'POST') {
        const raw = await readBody(req);
        const out = runtime.sandbox.doPost({ postData: { contents: raw } });
        runtime.saveDb();
        res.writeHead(200, { 'Content-Type': 'application/json; charset=utf-8' });
        res.end(out.getContent ? out.getContent() : JSON.stringify(out));
        return;
      }
    }

    sendJson(res, 404, { error: 'Not found' });
  } catch (err) {
    console.error('[LocalGAS Error]', err);
    sendJson(res, 500, { __gasError: err.message || String(err) });
  }
});

server.listen(PORT, '127.0.0.1', () => {
  console.log(`\n=============================================================`);
  console.log(`  Dilip Finance Pro — Local Google Apps Script Simulator`);
  console.log(`  App URL   : http://localhost:${PORT}/`);
  console.log(`  Sheet API : http://localhost:${PORT}/_gas_status`);
  console.log(`  DB File   : ${DB_PATH}`);
  console.log(`=============================================================\n`);
});
