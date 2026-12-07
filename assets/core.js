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

  var API = {
    normalize: normalize, isMobile: isMobile, isValid: isValid, mask: mask,
    byteLength: byteLength, classify: classify, variables: variables,
    render: render, parseCsv: parseCsv, parseRecipients: parseRecipients,
    check: check, cost: cost, SMS_BYTES: SMS_BYTES, LMS_BYTES: LMS_BYTES
  };
  if (typeof module !== "undefined" && module.exports) module.exports = API;
  else root.SmsCore = API;
})(typeof window !== "undefined" ? window : globalThis);
