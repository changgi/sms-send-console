/* console.js — 화면용 핵심 규칙(서버 app/core.py 의 거울).
 *
 * 서버가 최종 판정자다. 이 파일은 API 없이도 화면이 같은 결과를 보여 주도록
 * 미리 계산할 뿐이며, 서버가 연결되면 서버 응답을 우선한다.
 */
(function (root) {
  "use strict";

  var SMS_BYTES = 90, LMS_BYTES = 2000;
  var VAR = /\{([^{}\s][^{}]*)\}/g;

  function normalize(n) {
    if (!n) return "";
    var s = String(n).trim().replace(/[^0-9+]/g, "");
    if (s.indexOf("+82") === 0) s = "0" + s.slice(3);
    else if (s.indexOf("0082") === 0) s = "0" + s.slice(4);
    return s.replace(/^\+/, "");
  }
  function isMobile(n) { return /^01[016789]\d{7,8}$/.test(normalize(n)); }
  function isLandline(n) { return /^(02|0[3-6]\d)\d{7,8}$/.test(normalize(n)); }
  function isValid(n) { return isMobile(n) || isLandline(n); }
  function mask(n) {
    var s = normalize(n);
    if (s.length < 7) return Array(s.length + 1).join("*");
    return s.slice(0, 3) + "****" + s.slice(-4);
  }
  function byteLength(text) {
    var total = 0;
    for (var i = 0; i < text.length; i++) {
      var c = text.charCodeAt(i);
      total += c <= 0x7f ? 1 : c <= 0xffff ? 2 : 4;
    }
    return total;
  }
  function classify(text, hasImage) {
    var size = byteLength(text), chars = text.length;
    if (hasImage) return { kind: "MMS", bytes: size, chars: chars, limit: LMS_BYTES, over: Math.max(0, size - LMS_BYTES), parts: 1 };
    if (size <= SMS_BYTES) return { kind: "SMS", bytes: size, chars: chars, limit: SMS_BYTES, over: 0, parts: 1 };
    return { kind: "LMS", bytes: size, chars: chars, limit: LMS_BYTES,
             over: Math.max(0, size - LMS_BYTES), parts: Math.ceil(size / LMS_BYTES) };
  }
  function variables(text) {
    var out = [], seen = {}, m;
    VAR.lastIndex = 0;
    while ((m = VAR.exec(text || ""))) {
      var k = m[1].trim();
      if (k && !seen[k]) { seen[k] = 1; out.push(k); }
    }
    return out;
  }
  function render(text, values) {
    return (text || "").replace(VAR, function (_, name) {
      var k = name.trim();
      return values && values[k] != null ? String(values[k]) : "{" + k + "}";
    });
  }
  // 간단 CSV 파서 — 쉼표와 줄바꿈, 큰따옴표 지원(화면 미리보기용)
  function parseCsv(text) {
    var rows = [], row = [], cell = "", quoted = false;
    var src = (text || "").replace(/\r\n/g, "\n").replace(/\r/g, "\n");
    for (var i = 0; i < src.length; i++) {
      var ch = src[i];
      if (quoted) {
        if (ch === '"' && src[i + 1] === '"') { cell += '"'; i++; }
        else if (ch === '"') quoted = false;
        else cell += ch;
      } else if (ch === '"') quoted = true;
      else if (ch === ",") { row.push(cell); cell = ""; }
      else if (ch === "\n") { row.push(cell); rows.push(row); row = []; cell = ""; }
      else cell += ch;
    }
    row.push(cell);
    if (row.length > 1 || row[0].trim()) rows.push(row);
    return rows.filter(function (r) { return r.some(function (c) { return c.trim(); }); });
  }

  function parseRecipients(payload, template) {
    var names = variables(template);
    var rows = parseCsv(payload);
    if (!rows.length) return { list: [], duplicates: 0, invalid: 0, variables: names };
    var header = rows[0].map(function (c) { return c.trim(); });
    var lower = header.map(function (c) { return c.toLowerCase(); });
    var numberCol = -1;
    ["전화번호", "번호", "수신번호", "phone", "number", "to"].forEach(function (name) {
      var idx = lower.indexOf(name);
      if (numberCol < 0 && idx >= 0) numberCol = idx;
    });
    var hasHeader = numberCol >= 0, varCols = {}, body;
    if (hasHeader) {
      header.forEach(function (h, i) { if (i !== numberCol) varCols[h] = i; });
      body = rows.slice(1);
    } else {
      numberCol = 0;
      names.forEach(function (n, i) { varCols[n] = i + 1; });
      body = rows;
    }
    var seen = {}, list = [], duplicates = 0, invalid = 0;
    body.forEach(function (r) {
      if (r.length <= numberCol) return;
      var num = normalize(r[numberCol]);
      if (!num) return;
      if (seen[num]) { duplicates++; return; }
      seen[num] = 1;
      var values = {};
      Object.keys(varCols).forEach(function (name) {
        var idx = varCols[name];
        values[name] = idx < r.length ? r[idx].trim() : "";
      });
      if (!isValid(num)) { invalid++; list.push({ number: num, values: values, valid: false }); }
      else list.push({ number: num, values: values, valid: true });
    });
    return { list: list, duplicates: duplicates, invalid: invalid, variables: names };
  }

  function check(text, sender, allowed, hasImage) {
    var shape = classify(text, hasImage);
    var blockers = [];
    if (!text.trim()) blockers.push("본문이 비어 있습니다");
    if (shape.over > 0) blockers.push("LMS 한도를 " + shape.over + "바이트 초과합니다");
    if (/(광고|홍보|이벤트)/.test(text) && text.indexOf("수신거부") < 0) {
      blockers.push("광고성 문자에는 수신거부 안내가 필요합니다(정보통신망법 제50조)");
    }
    if (allowed && allowed.length) {
      var okSender = allowed.some(function (a) { return normalize(a) === normalize(sender); });
      if (!okSender) blockers.push("발신번호가 등록 목록에 없습니다(사전등록 필요)");
    }
    return { shape: shape, blockers: blockers };
  }
  function cost(count, kind) { return count * (kind === "SMS" ? 20 : 50); }

  /* ─────────────────────────────────────────────────────────────
   * 민감정보(PII) 사전 검사 — app/pii.py 의 거울 (0바이트, 브라우저 안에서만)
   *
   * hard(차단): 주민등록번호·카드번호 — 문자에 실려 나가면 되돌릴 수 없다.
   * warn(경고): 전화번호·계좌번호·이메일 — 안내 문구에 정당하게 들어갈 수 있다.
   * ───────────────────────────────────────────────────────────── */
  var PII_LABELS = { rrn: "주민등록번호", card: "카드번호", phone: "전화번호", acct: "계좌번호", email: "이메일" };
  var PII_ORDER = ["rrn", "card", "phone", "acct", "email"];
  var HARD = { rrn: 1, card: 1 };
  var RRN_HYPHEN = /[0-9]{6}-[0-9]{7}/g;
  var RRN_PLAIN = /[0-9]{13}/g;
  var CARD_SEP = /([0-9]{4})([- ]?)([0-9]{4})\2([0-9]{4})\2([0-9]{4})/g;
  var CARD_PLAIN = /[0-9]{16}/g;
  var PHONE_MOBILE = /01[016789][- ]?[0-9]{3,4}[- ]?[0-9]{4}/g;
  var PHONE_LAND = /0(?:2|[3-6][0-9])[- ]?[0-9]{3,4}[- ]?[0-9]{4}/g;
  var ACCT = /[0-9]{2,6}(?:-[0-9]{2,6}){1,3}/g;
  var EMAIL = /[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+/g;

  function isDigit(ch) { return ch >= "0" && ch <= "9"; }
  function digitsOf(text) {
    var out = "";
    for (var i = 0; i < text.length; i++) if (isDigit(text[i])) out += text[i];
    return out;
  }
  function isBoundary(text, start, end) {
    if (start > 0 && isDigit(text[start - 1])) return false;
    if (end < text.length && isDigit(text[end])) return false;
    return true;
  }
  function luhn(digits) {
    var total = 0;
    for (var i = 0; i < digits.length; i++) {
      var n = digits.charCodeAt(digits.length - 1 - i) - 48;
      if (i % 2 === 1) { n *= 2; if (n > 9) n -= 9; }
      total += n;
    }
    return total % 10 === 0;
  }
  function validRrn(text, start, end) {
    var d = digitsOf(text.slice(start, end));
    if (d.length !== 13 || !isBoundary(text, start, end)) return false;
    var month = parseInt(d.slice(2, 4), 10), day = parseInt(d.slice(4, 6), 10);
    if (!(month >= 1 && month <= 12 && day >= 1 && day <= 31)) return false;
    return "12345678".indexOf(d[6]) >= 0;
  }
  function validCard(text, start, end) {
    var d = digitsOf(text.slice(start, end));
    if (d.length !== 16 || !isBoundary(text, start, end)) return false;
    return luhn(d);
  }
  function matches(rx, text) {
    var out = [], m;
    rx.lastIndex = 0;
    while ((m = rx.exec(text)) !== null) {
      out.push([m.index, m.index + m[0].length]);
      if (m.index === rx.lastIndex) rx.lastIndex += 1;
    }
    return out;
  }
  function maskRrn(raw) {
    var d = digitsOf(raw);
    if (d.length !== 13) return new Array(raw.length + 1).join("*");
    return d.slice(0, 6) + "-" + d[6] + "******";
  }
  function maskCard(raw) {
    var d = digitsOf(raw);
    if (d.length !== 16) return new Array(raw.length + 1).join("*");
    return d.slice(0, 4) + "-****-****-" + d.slice(-4);
  }
  function maskEdges(raw) {
    var d = digitsOf(raw);
    if (d.length < 8) return new Array(raw.length + 1).join("*");
    var out = "", seen = 0;
    for (var i = 0; i < raw.length; i++) {
      var ch = raw[i];
      if (isDigit(ch)) {
        var keep = seen < 3 || seen >= d.length - 4;
        out += keep ? ch : "*";
        seen += 1;
      } else out += ch;
    }
    return out;
  }
  function maskAcct(raw) {
    var out = "", seen = 0;
    for (var i = 0; i < raw.length; i++) {
      var ch = raw[i];
      if (isDigit(ch)) { out += seen < 3 ? ch : "*"; seen += 1; }
      else out += ch;
    }
    return out;
  }
  function maskEmail(raw) {
    var at = raw.indexOf("@");
    if (at < 0) return "***";
    var local = raw.slice(0, at), domain = raw.slice(at + 1);
    var head = local.length >= 2 ? local.slice(0, 2) : local.slice(0, 1);
    return head + "***@" + domain;
  }
  var PII_MASKERS = { rrn: maskRrn, card: maskCard, phone: maskEdges, acct: maskAcct, email: maskEmail };

  function piiCandidates(text, rule) {
    var out = [], i, spans;
    function push(list) { for (var k = 0; k < list.length; k++) out.push(list[k]); }
    if (rule === "rrn") {
      spans = matches(RRN_HYPHEN, text).concat(matches(RRN_PLAIN, text));
      for (i = 0; i < spans.length; i++) if (validRrn(text, spans[i][0], spans[i][1])) out.push(spans[i]);
    } else if (rule === "card") {
      spans = matches(CARD_SEP, text).concat(matches(CARD_PLAIN, text));
      for (i = 0; i < spans.length; i++) if (validCard(text, spans[i][0], spans[i][1])) out.push(spans[i]);
    } else if (rule === "phone") {
      spans = matches(PHONE_MOBILE, text).concat(matches(PHONE_LAND, text));
      for (i = 0; i < spans.length; i++) if (isBoundary(text, spans[i][0], spans[i][1])) out.push(spans[i]);
    } else if (rule === "acct") {
      spans = matches(ACCT, text);
      for (i = 0; i < spans.length; i++) {
        var d = digitsOf(text.slice(spans[i][0], spans[i][1]));
        if (d.length >= 10 && d.length <= 16 && isBoundary(text, spans[i][0], spans[i][1])) out.push(spans[i]);
      }
    } else if (rule === "email") {
      out = matches(EMAIL, text);
    }
    return out;
  }

  function scanPii(text) {
    text = text || "";
    if (!text) return [];
    var claimed = [], found = [], r, i, j;
    for (r = 0; r < PII_ORDER.length; r++) {
      var rule = PII_ORDER[r];
      var spans = piiCandidates(text, rule);
      // 같은 시작이면 긴 것 먼저 (파이썬 쪽 정렬과 같게)
      spans.sort(function (a, b) { return a[0] - b[0] || (b[1] - b[0]) - (a[1] - a[0]); });
      for (i = 0; i < spans.length; i++) {
        var s = spans[i][0], e = spans[i][1], clash = false;
        for (j = 0; j < claimed.length; j++) if (s < claimed[j][1] && claimed[j][0] < e) { clash = true; break; }
        if (clash) continue;
        claimed.push([s, e]);
        found.push({ type: rule, label: PII_LABELS[rule], start: s, end: e,
                     masked: PII_MASKERS[rule](text.slice(s, e)), hard: wholeNumber(rule) });
      }
    }
    found.sort(function (a, b) { return a.start - b.start; });
    return found;
  }
  function wholeNumber(rule) { return rule === "rrn" || rule === "card"; }

  function maskPii(text, findings) {
    if (!text) return text;
    var items = findings || scanPii(text);
    if (!items.length) return text;
    var out = "", cursor = 0;
    items.slice().sort(function (a, b) { return a.start - b.start; }).forEach(function (f) {
      out += text.slice(cursor, f.start) + f.masked;
      cursor = f.end;
    });
    return out + text.slice(cursor);
  }

  function piiSummary(findings) {
    var byType = {}, order = [];
    (findings || []).forEach(function (f) {
      if (!byType[f.type]) { byType[f.type] = { type: f.type, label: f.label, count: 0, hard: f.hard, samples: [] }; order.push(f.type); }
      byType[f.type].count += 1;
      if (byType[f.type].samples.length < 3 && byType[f.type].samples.indexOf(f.masked) < 0) byType[f.type].samples.push(f.masked);
    });
    var hardTotal = (findings || []).filter(function (f) { return f.hard; }).length;
    var blockers = [];
    order.forEach(function (t) {
      if (byType[t].hard && blockers.indexOf(byType[t].label + "가 본문에 있습니다 — 마스킹 후 발송하세요") < 0) {
        blockers.push(byType[t].label + "가 본문에 있습니다 — 마스킹 후 발송하세요");
      }
    });
    return { total: (findings || []).length, hardTotal: hardTotal,
             byType: order.map(function (t) { return byType[t]; }), blockers: blockers };
  }

  var API = {
    normalize: normalize, isMobile: isMobile, isValid: isValid, mask: mask,
    byteLength: byteLength, classify: classify, variables: variables,
    render: render, parseCsv: parseCsv, parseRecipients: parseRecipients,
    check: check, cost: cost, SMS_BYTES: SMS_BYTES, LMS_BYTES: LMS_BYTES,
    scanPii: scanPii, maskPii: maskPii, piiSummary: piiSummary, PII_LABELS: PII_LABELS
  };
  if (typeof module !== "undefined" && module.exports) module.exports = API;
  else root.SmsCore = API;
})(typeof window !== "undefined" ? window : globalThis);
