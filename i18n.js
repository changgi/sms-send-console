/*!
 * KO/EN bilingual switch — dictionary overlay, zero network requests. (v3)
 *
 *   <script src="i18n.js" data-theme="light" data-slot=".topbar__inner" defer></script>
 *
 * Language choice, in order:
 *   1) ?lang=ko|en
 *   2) localStorage pick of a manual toggle
 *   3) automatic: Asia/Seoul timezone or a Korean browser locale -> ko, otherwise en
 * Writes <html lang="en" data-lang="en"> so hub-nav.js follows.
 * The KO/EN control sits in the page header (data-slot) and falls back to a fixed pill.
 * Dictionary keys are Korean strings exactly as rendered; values are the English edition.
 */
(function () {
  'use strict';

  var DICT = {
"(광고)": "(Ad)",
")가 다시 합니다.": ").",
")으로 통일했습니다. 키가 없으면 mock 으로만 동작하며, 발송사가 바뀌어도 화면·검사·이력은 그대로입니다.": "). Without a key it runs as mock only, and changing provider leaves the screen, checks and history unchanged.",
", 발송사 어댑터는": ", the provider adapters in",
", 화면은 이 페이지 그대로입니다.": ", and the screen is this very page.",
"010****5678 · LMS · 120바이트": "010****5678 · LMS · 120 bytes",
"010-1111-2222 (예시 등록번호)": "010-1111-2222 (example registered number)",
"02-1234-5678 (예시 대표번호)": "02-1234-5678 (example main line)",
"0명": "0 recipients",
"1 · 보내는 사람": "1 · Sender",
"2 · 받는 사람": "2 · Recipients",
"2026 · 송창기": "2026 · Song Chang-gi",
"2명 · 중복 1 · 오류 1": "2 recipients · 1 duplicate · 1 invalid",
"3 · 본문": "3 · Message",
"3-1 · 민감정보 사전 검사": "3-1 · Sensitive-data pre-check",
"3-1 · 민감정보 사전 검사 이상 없음": "3-1 · Sensitive-data pre-check — no issues",
"4 · 보내기 전 점검": "4 · Pre-send check",
"5 · 발송 결과": "5 · Results",
"E.164 형식 변환, 국가별 발신 권한 필요": "Converts to E.164; sending rights are country-specific",
"GitHub 저장소": "GitHub repository",
"HMAC-SHA256 서명, 발신번호 사전등록 필수": "HMAC-SHA256 signature, sender number must be pre-registered",
"Send console · check before send": "Send console · check before send",
"{변수}": "{variable}",
"{소속}": "{team}",
"{이름}": "{name}",
"{이름}님, {소속} 교육 안내입니다. · 일시: 12월 15일 14:00 · 장소: 기록관리교육센터 3층 문의는 이 번호로 회신해 주세요.": "{name}, this is a notice about {team} training. · When: 15 December, 14:00 · Where: Records Management Training Centre, 3rd floor. Reply to this number with any questions.",
"가 다시 적용하고, 막히면 422로 거부합니다.": ", and anything blocked is refused with a 422.",
"가린 이력": "Masked history",
"검사는 이 브라우저 안에서만 합니다(0바이트 전송). 주민등록번호·카드번호는 발송을 막고, 전화·계좌·이메일은 알리기만 합니다.": "The check happens only in this browser (zero bytes sent). Resident registration and card numbers block the send; phone numbers, accounts and e-mail are only flagged.",
"검사하고 발송": "Check and send",
"결과": "Results",
"결과 CSV 내려받기": "Download results CSV",
"공급자": "Provider",
"광고성 문자 표기": "Advertising label",
"광고성 정보는 원칙적으로 21시~08시 발송이 제한됩니다. 업무 안내라도 수신자가 동의한 범위를 확인하세요.": "Advertising messages are restricted from 21:00 to 08:00. Even for work notices, confirm the scope the recipient agreed to.",
"구역 이동": "Section navigation",
"국내 발송": "Domestic",
"규정": "Rules",
"기본 모의 발송": "Mock by default",
"기본 모의 발송 · 실발송은 설정": "Mock by default · real sending must be configured",
"기본값·시험": "Defaults & tests",
"기본이 모의 발송": "Mock is the default",
"기술보다 먼저 확인할 것": "What to check before the technology",
"김철수님, 기록관리과 교육 안내입니다. · 일시: 12월 15일 14:00 · 장소: 기록관리교육센터 3층 문의는 이 번호로 회신해 주세요.": "Kim Cheol-su, this is a notice about Records Division training. · When: 15 December, 14:00 · Where: Records Management Training Centre, 3rd floor. Reply to this number with any questions.",
"등록 확인": "Check registration",
"로 들어갑니다. 중복은 한 번만 보내고, 잘못된 번호는 이유와 함께 남깁니다.": " in the body. Duplicates are sent once, and bad numbers are kept with their reason.",
"로 테스트 번호만 허용하고, IP당 시간당·하루 총량을 제한합니다.": " allows only test numbers and limits the hourly and daily volume per IP.",
"로그·이력": "Logs",
"로컬에서 5분": "Five minutes locally",
"를 지정하지 않으면 mock 입니다. 실제로 나가지 않고 결과 형식만 확인합니다.": " is not set, it is mock: nothing leaves and only the result format is checked.",
"를 지정합니다. 그 전까지는 어떤 요청도 실제로 나가지 않습니다.": ". Until then no request actually leaves.",
"만 둡니다.": ".",
"만 통과합니다(전기통신사업법 제84조의2).": " pass (Telecommunications Business Act, Article 84-2).",
"명단 붙여넣기 (CSV 또는 줄바꿈)": "Paste recipients (CSV or one per line)",
"명단 붙여넣기 (CSV 또는 줄바꿈) 2명 · 중복 1 · 오류 1": "Paste recipients (CSV or one per line) 2 recipients · 1 duplicate · 1 invalid",
"명단·본문·변수·발신번호를 보내기 전에 검사하는 로컬 도구. 기본은 모의 발송이고, 서버가 화면과 같은 규칙으로 다시 검사합니다.": "A local tool that checks the list, body, variables and sender number before sending. Mock is the default, and the server re-checks with the same rules as the screen.",
"모든 키는 환경변수로만 읽고,": "Every key is read from environment variables only;",
"모의 발송": "Mock send",
"모의 발송(실제로 보내지 않음)": "Mock send (nothing actually goes out)",
"문자 내용": "Message",
"문자 발송은 기술 문제가 아니라 규정 문제로 막히는 일이 많습니다. 아래 세 가지는 발송사 콘솔에서 먼저 해결해야 합니다.": "Text sending is often blocked by rules rather than technology. These three are settled first in the provider console.",
"문자 발신 콘솔": "SMS send console",
"문자 발신 콘솔 — 보내기 전에 확인한다": "SMS send console — check before you send",
"문자는 되돌릴 수 없습니다. 잘못된 번호로 한 통, 빈 이름으로 한 통, 한도를 넘긴 본문 한 통은": "A text cannot be taken back. One message to a wrong number, one with an empty name, one body over the limit — they are all",
"민감정보 가리기": "Mask sensitive data",
"민감정보 사전 차단": "Sensitive-data guard",
"민감정보 차단 · 원클릭 가리기": "Blocks sensitive data · one-click masking",
"바로가기": "Shortcuts",
"바이트": "bytes",
"발송 결과 목록": "Send results",
"발송 도구의 사고는 대부분 \"한 번 더 확인\"으로 막힙니다. 이 콘솔은 화면·서버·발송사·기록 네 층에서 같은 규칙을 다시 봅니다.": "Most sending accidents are stopped by checking once more. This console re-checks the same rules at four layers: screen, server, provider and record.",
"발송 전 규정": "Rules before sending",
"발송사": "Providers",
"발송사 어댑터": "Provider adapters",
"발신번호": "Sender number",
"발신번호 사전등록": "Pre-registered sender number",
"발신번호 사전등록 확인": "Sender number pre-registration",
"발신번호 직접 입력": "Enter a sender number manually",
"버전:": "Version:",
"번호": "Number",
"보내기 전에 확인하는 문자 콘솔": "An SMS console that checks before you send",
"보내지 않고 막습니다.": "blocks the send.",
"복사": "Copy",
"본문·명단에서 민감정보를 찾지 못했습니다.": "No sensitive data found in the message or the list.",
"본문·명단의 주민등록번호·카드번호는 발송을 막고, 전화·계좌·이메일은 경고합니다. 검사는 브라우저 안에서만(0바이트) —": "Resident registration and card numbers in the message or list block the send; phone numbers, accounts and e-mail produce a warning. The check runs only in the browser (zero bytes) —",
"본문에서 찾은 변수": "Variables found in the message",
"본문으로 건너뛰기": "Skip to content",
"사고를 막는 다섯 겹": "Five layers that stop accidents",
"사유": "Reason",
"사전 등록된 번호": "pre-registered with the provider",
"서버: FastAPI · Python 3.10+": "Server: FastAPI · Python 3.10+",
"서버가 다시 검사": "The server checks again",
"서버가 연결되지 않았으므로 화면에서만 검사합니다. 같은 검사를 서버(": "The server is not connected, so the check runs on screen only. The server runs the same check at (",
"서버는 FastAPI 한 파일입니다. 명단 검사 규칙은": "The server is a single FastAPI file. The list rules live in",
"세 공급자를 같은 모양(": "All three providers share one shape (",
"송창기 · 기록관리 × AI": "Song Chang-gi · records × AI",
"수신자 화면 미리보기": "Preview as the recipient sees it",
"식별자": "ID",
"실발송 모드에서는 발송사에": "In live mode only numbers",
"실발송으로 바꾸려면": "To switch to live sending, copy",
"실제 발송 없음, 결과 형식 검증": "No real send, result format only",
"실행": "Run",
"아직 발송 기록이 없습니다.": "No send history yet.",
"안전장치": "Safeguards",
"안전장치 네 겹": "Four layers of protection",
"야간 발송 제한": "Night-time restriction",
"약 100원": "about KRW 100",
"어댑터 하나로 갈아 끼운다": "Swap one adapter",
"없음": "none",
"에 있습니다. 저장소에는": " holds them. The repository keeps only",
"열을 찾고, 나머지 열은 본문의": "column, and the remaining columns fill the",
"예상 요금": "Estimated cost",
"와 같은 규칙입니다.": " — the same rules.",
"용도": "Use",
"유효한 수신자가 없습니다": "No valid recipients",
"을 복사해 키를 채우고": " and fill in the keys, then set",
"이 콘솔은 발송 버튼을 누르기 전에 명단·본문·변수·발신번호를 검사하고, 기본값을 모의 발송으로 둡니다.": "This console checks the list, the body, the variables and the sender number before the send button, and leaves mock sending as the default.",
"이력에는": "History keeps only",
"이력은 번호를 가려서 저장": "History keeps masked numbers",
"이미 상대방의 휴대폰에 있습니다.": "already on the other person's phone.",
"이상 없음": "No issues",
"전기통신사업법 제84조의2. 미등록 발신번호는 통신사가 차단합니다. 발송사 콘솔에서 본인인증 또는 서류로 등록합니다.": "Telecommunications Business Act, Article 84-2. Carriers block unregistered sender numbers. Register one in the provider console by identity verification or documents.",
"전화번호": "Phone number",
"전화번호,이름,소속 010-1234-5678,김철수,기록관리과 010-2222-3333,이영희,교육센터 010-2222-3333,중복번호,교육센터 12345,잘못된번호,교육센터": "phone,name,team 010-1234-5678,Kim Cheol-su,Records Division 010-2222-3333,Lee Yeong-hui,Training Centre 010-2222-3333,Duplicate,Lee Yeong-hui 12345,Bad Number,Training Centre",
"정보통신망법 제50조. 광고성 정보에는": "Network Act, Article 50. Advertising messages need",
"정적 데모 · 실제 발송 없음": "Static demo · nothing is sent",
"정적 데모에서는 어떤 문자도 실제로 발송되지 않습니다": "In this static demo no message is ever actually sent",
"직접 입력…": "Enter manually…",
"처럼 가린 번호만 남습니다. 본문은 결과 CSV에만, 사용자가 원할 때만.": " — a masked number. The body is kept only in the results CSV, and only when you ask.",
"첫 줄이 머리글이면": "If the first line is a header, it finds the",
"출처 · 라이선스": "Source & licence",
"코드: MIT · 송창기": "Code: MIT · Song Chang-gi",
"콘솔": "Console",
"콘솔로 돌아가기": "Back to the console",
"키는 저장소에 없습니다.": "No keys in the repository.",
"특징": "Notes",
"표기와 무료 수신거부 방법이 필요합니다. 콘솔이 본문에서 이 누락을 잡습니다.": " label and a free opt-out method. The console catches this omission in the body.",
"필요한 설정": "Required setup",
"한글 45자(90바이트)까지 SMS, 2,000바이트까지 LMS입니다. 값이 없는 변수는": "Up to 45 Korean characters (90 bytes) is SMS; up to 2,000 bytes is LMS. A variable with no value",
"해외·국제": "Overseas / international",
"형식": "Format",
"형식이 잘못된 번호 1건은 발송에서 제외됩니다": "One number with a bad format is left out of the send",
"화면 검사를 신뢰하지 않습니다. 같은 규칙을": "The screen check is not trusted. The same rules are applied again by",
"화이트리스트·한도": "Allow-list & quotas",
"주민등록번호": "Resident number",
"카드번호": "Card number",
"계좌번호": "Account number",
"이메일": "E-mail",
"수신번호": "Recipient number",
"발신번호가 등록 목록에 없습니다(사전등록 필요)": "The sender number is not on the registered list (pre-registration required)",
"본문이 비어 있습니다": "The body is empty",
"광고성 문자에는 수신거부 안내가 필요합니다(정보통신망법 제50조)": "Advertising messages need an opt-out notice (Network Act, Art. 50)",
"미등록": "not registered",
"번호 필요": "number needed",
"본문을 입력하세요": "Enter the body",
"변수 없음": "no variables",
"명단": "recipients",
"경고": "warning",
"성공": "Sent",
"실패": "Failed",
"복사됨": "Copied",
"수동 복사": "Copy manually",
"차단 사유를 먼저 해결해야 발송할 수 있습니다.": "Clear the blockers before sending.",
"먼저 발송해 주세요.": "Send first.",
"서버 응답을 표시합니다. 모의 발송 결과에는 dry- 식별자가 붙습니다.": "Showing the server response. Mock results carry a dry- identifier.",
"화면에서 계산한 결과입니다(서버 미연결). 실제 발송은 일어나지 않았습니다.": "Computed on screen (no server). Nothing was actually sent.",
"서버 응답이 없어 화면 결과로 대체했습니다.": "No server response — the on-screen result is shown instead.",
"서버가 거부했습니다:": "The server refused:",
"본문의 민감정보를 가렸습니다. 가린 뒤 내용을 다시 확인하고 발송하세요.": "Personal data in the body was masked. Read it again before sending.",
"는": "is in",
"API 연결 ·": "API connected ·"
};
  var RULES = [["([0-9]+)명 · 오류 ([0-9]+)", "", "$1 recipients · $2 invalid"], ["^\\s*(\\d+)명 · 중복 (\\d+) · 오류 (\\d+)\\s*$", "", "$1 recipients · $2 duplicate · $3 invalid"], ["^\\s*(\\d+)명\\s*$", "", "$1 recipients"], ["^\\s*약 ([\\d,]+)원\\s*$", "", "about KRW $1"], ["^(\\S+)님, (.+?) 교육 안내입니다\\.", "", "$1, this is a notice about the $2 training."], ["^(SMS|LMS) · (\\d[\\d,]*)바이트$", "", "$1 · $2 bytes"], ["· (\\d[\\d,]*)바이트$", "", "· $1 bytes"], ["^형식이 잘못된 번호 (\\d+)건은 발송에서 제외됩니다$", "", "$1 malformed numbers are left out"], ["^변수 값이 비어 있는 수신자 (\\d+)명$", "", "$1 recipients missing a variable value"], ["^발송 전 검사 통과 — (\\d+)명에게 (.+) 1건씩$", "", "Pre-send check passed — one $2 each to $1 recipients"], ["^명단에 (.+)가 있습니다 — 변수로 본문에 들어가면 발송이 막힙니다$", "", "$1 is in the recipient list — it blocks sending if a variable puts it in the body"], ["^(.+)가 본문에 있습니다 — 마스킹 후 발송하세요$", "", "$1 is in the body — mask it before sending"], ["^LMS 한도를 (\\d+)바이트 초과합니다$", "", "over the LMS limit by $1 bytes"]];
  var TITLE_EN = "SMS send console — check before you send";
  var META_EN = {"description": "Paste a list, write the body, and this console checks bytes, format, variables and the sender number before anything goes out. Mock sending is the default; real sending only happens when you configure it.", "og:title": "SMS send console — check before you send", "og:description": "Recipients, body, variables and sender number checked before sending. Mock by default; real sending needs explicit configuration.", "og:locale": "en_US"};
  var SITE_CSS = "";

  var KO = /[\uac00-\ud7af]/;
  var KO_G = /[\uac00-\ud7af]/g;
  var script = document.currentScript || document.querySelector('script[src*="i18n.js"]');
  var ds = (script && script.dataset) || {};
  var theme = ds.theme || 'light';
  var slotSel = ds.slot || '';
  var LS_KEY = ds.ls || 'pickle-lang';

  var params;
  try { params = new URLSearchParams(location.search); } catch (e) { params = null; }

  function stored() {
    try {
      var v = localStorage.getItem(LS_KEY);
      return v === 'ko' || v === 'en' ? v : '';
    } catch (e) { return ''; }
  }
  function remember(l) { try { localStorage.setItem(LS_KEY, l); } catch (e) {} }

  function detect() {
    var p = params && String(params.get('lang') || '').toLowerCase();
    if (p === 'ko' || p === 'en') return { lang: p, source: 'url' };
    var s = stored();
    if (s) return { lang: s, source: 'stored' };
    try {
      var tz = (Intl.DateTimeFormat().resolvedOptions().timeZone || '');
      var nl = String(navigator.language || navigator.userLanguage || '').toLowerCase();
      if (tz === 'Asia/Seoul' || /^ko\b/.test(nl) || /^ko-/.test(nl)) return { lang: 'ko', source: 'auto' };
    } catch (e) {}
    return { lang: 'en', source: 'auto' };
  }

  var pick = detect();
  var isEN = pick.lang === 'en';

  function norm(s) { return String(s == null ? '' : s).replace(/\s+/g, ' ').trim(); }

  function lookup(s) {
    var k = norm(s);
    if (!k || !KO.test(k)) return null;
    return Object.prototype.hasOwnProperty.call(DICT, k) ? DICT[k] : null;
  }

  /* Dynamic strings (counts, dates, numbers) — an ordered rule list per site. */
  function eok(n) {
    if (!isFinite(n)) return null;
    var v, u;
    if (n >= 10000) { v = n / 10000; u = 'tn'; }
    else if (n >= 10) { v = n / 10; u = 'bn'; }
    else { v = n * 100; u = 'm'; }
    var d = v >= 100 ? 0 : 1;
    return 'KRW ' + v.toFixed(d).replace(/\.0$/, '') + u;
  }

  function ruleify(s) {
    if (!KO.test(s)) return null;
    /* the DOM may use non-breaking spaces; rules are written with plain ones */
    s = String(s).replace(/[\u00a0\u2007\u202f]/g, ' ').replace(/\s+/g, ' ').trim();
    var out = s;
    for (var i = 0; i < RULES.length; i++) {
      var r = RULES[i], fmt = r[3] || '';
      try {
        if (fmt === 'eok') {
          out = out.replace(new RegExp(r[0], r[1] || 'g'), function (m, g1) {
            var t = eok(parseFloat(String(g1).replace(/,/g, '')));
            return t == null ? m : t;
          });
        } else if (fmt === 'map') {
          /* replacement $n pulls capture n through the dictionary (station names…) */
          out = out.replace(new RegExp(r[0], r[1] || 'g'), function () {
            var caps = Array.prototype.slice.call(arguments, 1, -2);
            return String(r[2]).replace(/\$(\d)/g, function (_, d) {
              var g = caps[Number(d) - 1];
              if (g == null) return '';
              var t = lookup(g);
              return t != null ? t : g;
            });
          });
        } else {
          out = out.replace(new RegExp(r[0], r[1] || 'g'), r[2]);
        }
      } catch (e) { /* noop */ }
    }
    if (out === s) return null;
    var before = (s.match(KO_G) || []).length, after = (out.match(KO_G) || []).length;
    return !after || after <= before * 0.4 ? out : null;
  }

  var ATTRS = ['placeholder', 'aria-label', 'title', 'alt', 'aria-description'];

  function applyAttrs(root) {
    var els = root.querySelectorAll('[placeholder],[aria-label],[title],[alt],[aria-description]');
    for (var i = 0; i < els.length; i++) {
      var el = els[i];
      for (var j = 0; j < ATTRS.length; j++) {
        var a = ATTRS[j], v = el.getAttribute(a);
        if (!v || !KO.test(v)) continue;
        var t = lookup(v) || ruleify(v);
        if (t != null && t !== v) el.setAttribute(a, t);
      }
    }
  }

  /* A text node inside <pre>/<code> can hold several lines; translate line by line so the
     terminal layout and its indentation survive. */
  function applyLines(n) {
    var raw = n.nodeValue;
    if (raw.indexOf('\n') < 0) return null;
    var lines = raw.split('\n'), hit = false;
    for (var i = 0; i < lines.length; i++) {
      var m = lines[i].match(/^(\s*)([\s\S]*?)(\s*)$/);
      if (!m || !KO.test(m[2])) continue;
      var t = lookup(m[2]) || ruleify(m[2]);
      if (t != null) { lines[i] = m[1] + t + m[3]; hit = true; }
    }
    return hit ? lines.join('\n') : null;
  }

  function applyTextNodes(root) {
    var walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, null);
    var jobs = [], n, t, r;
    while ((n = walker.nextNode())) {
      if (!n.nodeValue || !KO.test(n.nodeValue)) continue;
      var p = n.parentElement;
      if (p && p.closest('script,style,noscript')) continue;
      t = lookup(n.nodeValue);
      if (t != null) { jobs.push([n, t, 1]); continue; }
      var pl = applyLines(n);
      if (pl != null) { jobs.push([n, pl, 0]); continue; }
      r = ruleify(n.nodeValue);
      if (r != null) jobs.push([n, r, 0]);
    }
    for (var i = 0; i < jobs.length; i++) {
      var node = jobs[i][0], val;
      if (jobs[i][2]) {
        var raw = node.nodeValue;
        var lead = (raw.match(/^\s*/) || [''])[0];
        var trail = (raw.match(/\s*$/) || [''])[0];
        val = lead + jobs[i][1] + trail;
      } else {
        val = jobs[i][1];
      }
      /* writing the same text back would still queue a mutation and spin the observer */
      if (val !== node.nodeValue) node.nodeValue = val;
    }
  }

  /* Block pass: a sentence split by inline markup (<b>, <br>, <em>) is matched whole.
     Interactive or media descendants are never replaced unless the EN edition carries
     its own matching markup, so links, buttons, images and players keep working. */
  var BLOCK_SEL = 'h1,h2,h3,h4,h5,h6,p,li,td,th,summary,figcaption,dt,dd,blockquote,caption,label,div,strong,em,b,small';
  var GUARD = 'a,button,input,select,textarea,img,svg,video,iframe,audio,[role="button"],[onclick]';

  function applyBlocks(root) {
    var els = root.querySelectorAll(BLOCK_SEL);
    for (var i = 0; i < els.length; i++) {
      var el = els[i];
      if (!el.children.length) continue;
      if (!KO.test(el.textContent)) continue;
      var t = lookup(el.innerText) || lookup(el.textContent);
      if (t == null) continue;
      if (el.querySelector(GUARD) && t.indexOf('<a ') === -1 && t.indexOf('<button') === -1) continue;
      /* never throw away ids, tables, lists, lists of charts or media — the page's own
         scripts look these up after load */
      if (el.querySelector('[id],table,ul,ol,svg,canvas,pre,img,video,iframe,audio,input,select,textarea')
          && t.indexOf('id=') < 0) continue;
      /* idempotent: a translation that still holds Korean (a source filename, a hanja cell)
         must not be re-applied on every pass, or the observer would spin forever */
      if (el.getAttribute('data-ls-en') === t) continue;
      el.setAttribute('data-ls-en', t);
      el.innerHTML = t;
    }
  }

  function setMeta() {
    if (!isEN) return;
    if (TITLE_EN && document.title !== TITLE_EN) document.title = TITLE_EN;
    for (var k in META_EN) {
      if (!Object.prototype.hasOwnProperty.call(META_EN, k)) continue;
      var el = document.querySelector('meta[name="' + k + '"],meta[property="' + k + '"]');
      if (el) el.setAttribute('content', META_EN[k]);
    }
  }

  function applyAll() {
    applyBlocks(document.body);
    applyTextNodes(document.body);
    applyAttrs(document.body);
    setMeta();
    document.documentElement.lang = 'en';
    document.documentElement.setAttribute('data-lang', 'en');
  }

  /* ── KO/EN control — header slot, fixed pill as fallback ─────────────────── */
  var CSS = '' +
    '.ls{--ls-line:rgba(127,127,127,.42);--ls-hover:rgba(127,127,127,.14);--ls-on:rgba(127,127,127,.20);' +
    '--ls-ink:#0f172a;color:var(--ls-ink);' +
    'display:inline-flex;align-items:center;gap:0;flex:0 0 auto;padding:2px;border:1px solid var(--ls-line);' +
    'border-radius:999px;font:800 12px/1 ui-sans-serif,system-ui,-apple-system,"Segoe UI",Roboto,"Apple SD Gothic Neo","Malgun Gothic",sans-serif;' +
    'letter-spacing:.04em;vertical-align:middle}' +
    '.ls[data-ink="light"]{--ls-ink:#f5f7fa;--ls-line:rgba(255,255,255,.30);--ls-hover:rgba(255,255,255,.12);--ls-on:rgba(255,255,255,.18)}' +
    '.ls a{display:inline-flex;align-items:center;justify-content:center;min-width:44px;min-height:44px;padding:0 10px;' +
    'border-radius:999px;color:var(--ls-ink);text-decoration:none;transition:background-color .18s,color .18s}' +
    '.ls a:hover{background:var(--ls-hover)}' +
    '.ls a:focus-visible{outline:2px solid currentColor;outline-offset:2px}' +
    '.ls a[aria-current="true"]{background:var(--ls-on);text-decoration:underline;text-underline-offset:3px;text-decoration-thickness:2px}' +
    '.ls-sep{width:1px;height:14px;background:var(--ls-line)}' +
    '.ls .ls-d{display:contents}' +
    '.ls .ls-m{display:none}' +
    '@media (max-width:640px){.ls .ls-d{display:none}.ls .ls-m{display:inline-flex}}' +
    '#ls-fixed{position:fixed;left:12px;bottom:calc(12px + env(safe-area-inset-bottom));z-index:2147483000;' +
    'background:rgba(18,22,30,.86);color:#f8fafc;--ls-ink:#f8fafc;--ls-line:rgba(255,255,255,.32);' +
    '--ls-hover:rgba(255,255,255,.14);--ls-on:rgba(255,255,255,.22);' +
    '-webkit-backdrop-filter:blur(12px);backdrop-filter:blur(12px);box-shadow:0 6px 22px rgba(0,0,0,.28)}' +
    '#ls-fixed[data-inv="1"]{background:rgba(255,255,255,.92);color:#0f172a;--ls-ink:#0f172a;' +
    '--ls-line:rgba(15,23,42,.18);--ls-hover:rgba(15,23,42,.06);--ls-on:rgba(15,23,42,.12)}' +
    '#ls-fixed{box-sizing:border-box}' +
    '@media print{.ls,#ls-fixed{display:none}}';

  function hrefFor(lang) {
    var u;
    try { u = new URL(location.href); } catch (e) { return lang === 'en' ? '?lang=en' : '?lang=ko'; }
    u.searchParams.set('lang', lang);
    return u.pathname + (u.search || '') + u.hash;
  }

  function esc(s) { return String(s).replace(/"/g, '%22').replace(/</g, '%3C'); }

  function buildSwitch() {
    if (document.getElementById('ls-fixed') || document.querySelector('.ls')) return;
    var st = document.createElement('style');
    st.textContent = CSS + SITE_CSS;
    document.head.appendChild(st);

    var box = document.createElement('div');
    box.className = 'ls';
    box.setAttribute('data-ink', ds.ink || 'dark');
    box.setAttribute('role', 'group');
    box.setAttribute('aria-label', isEN ? 'Language' : 'Language / 언어');
    box.innerHTML =
      '<span class="ls-d">' +
      '<a href="' + esc(hrefFor('ko')) + '" lang="ko" hreflang="ko" data-set-lang="ko"' + (isEN ? '' : ' aria-current="true"') + '>KO</a>' +
      '<span class="ls-sep" aria-hidden="true"></span>' +
      '<a href="' + esc(hrefFor('en')) + '" lang="en" hreflang="en" data-set-lang="en"' + (isEN ? ' aria-current="true"' : '') + '>EN</a>' +
      '</span>' +
      '<a class="ls-m" href="' + esc(hrefFor(isEN ? 'ko' : 'en')) + '" lang="' + (isEN ? 'ko' : 'en') + '"' +
      ' hreflang="' + (isEN ? 'ko' : 'en') + '" data-set-lang="' + (isEN ? 'ko' : 'en') + '"' +
      ' aria-label="' + (isEN ? 'View in Korean' : 'View in English') + '">' + (isEN ? 'KO' : 'EN') + '</a>';

    var host = null;
    if (slotSel) {
      try { host = document.querySelector(slotSel); } catch (e) { host = null; }
    }
    if (host) host.appendChild(box);
    else { box.id = 'ls-fixed'; document.body.appendChild(box); }

    box.addEventListener('click', function (ev) {
      var a = ev.target.closest ? ev.target.closest('[data-set-lang]') : null;
      if (a) remember(a.getAttribute('data-set-lang'));
    });
  }

  function start() {
    if (isEN) applyAll();
    buildSwitch();
    if (!isEN) return;
    /* run as soon as the page rewrites itself (live dashboards redraw every tick), but
       never re-enter from our own edits */
    /* Re-apply from a macrotask, never from a microtask: a page that redraws itself must be
       allowed to paint, and a cheap periodic sweep covers live dashboards that rewrite text
       between mutations. */
    var timer = null;
    function pass() {
      timer = null;
      try { applyAll(); } catch (e) { /* noop */ }
    }
    function schedule() { if (!timer) timer = setTimeout(pass, 0); }
    var obs = new MutationObserver(schedule);
    obs.observe(document.body, { childList: true, subtree: true, characterData: true });
    var sweeps = 0;
    var sweep = setInterval(function () {
      pass();
      if (++sweeps > 60) clearInterval(sweep);   /* ~9 s of cover for live redraws */
    }, 150);
  }

  function boot() {
    var delay = Number(ds.delay || 0);
    if (ds.when === 'load') setTimeout(start, delay || 150);
    else start();
  }
  if (document.readyState === 'complete') boot();
  else if (ds.when === 'load') window.addEventListener('load', boot);
  else if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot);
  else boot();

  window.__lsPick = pick;
})();
