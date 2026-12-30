
(function () {
  var EMAIL = 'lva@sstmk.ru';
  var DEFAULTS = {
    brandTm: 'ИМПУЛЬС',
    brandSub: 'прецизионное кондиционирование • ООО «Системотехника»',
    orgName: 'ООО «Системотехника»',
    reqAddr: '125239, г. Москва, ул. Коптевская, д. 73, стр. 1',
    reqTel: '+7 (495) 255-03-39',
    reqMail: 'info@sstmk.ru',
    reqSite: 'www.sstmk.ru',
    subject: 'Опросный лист «Импульс» (ООО «Системотехника») на прецизионный кондиционер'
  };

  function fmt(val) { return (val || '').trim(); }
  function fmtRub(v) { return Math.round(v).toLocaleString('ru-RU') + ' ₽'; }

  /* ---------- Навигация ---------- */
  function route() {
    var id = (location.hash || '#home').slice(1);
    if (!document.getElementById('page-' + id)) id = 'home';
    document.querySelectorAll('.site-page').forEach(function (p) { p.hidden = (p.id !== 'page-' + id); });
    document.querySelectorAll('.nav-link').forEach(function (a) {
      a.classList.toggle('active', a.getAttribute('href') === '#' + id);
    });
    window.scrollTo(0, 0);
  }
  window.addEventListener('hashchange', route);

  /* ---------- Экспресс-подбор ---------- */
  function expressSend() {
    var g = function (id) { return document.getElementById(id); };
    var obj = g('exObj') ? g('exObj').value : '';
    var pow = g('exPow') ? g('exPow').value : '';
    var cls = g('exCls') ? g('exCls').value : '';
    var name = g('exName') ? g('exName').value.trim() : '';
    var contact = g('exContact') ? g('exContact').value.trim() : '';
    var note = g('exNote') ? g('exNote').value.trim() : '';
    if (!obj || !pow) { g('exStatus').textContent = 'Выберите тип объекта и мощность — это минимум для предварительного подбора.'; return; }
    var lines = ['ЭКСПРЕСС-ПОДБОР ТМ «ИМПУЛЬС» — ГК «Системотехника»', 'Дата: ' + new Date().toLocaleString('ru-RU'), '', 'Тип объекта: ' + obj, 'Требуемая мощность охлаждения: ' + pow, 'Класс ЦОД / резервирование: ' + (cls || '—'), 'Контакт: ' + (name || '—'), 'Связь: ' + (contact || '—')];
    if (note) lines.push('Комментарий: ' + note);
    var body = lines.join('\n');
    downloadText('Экспресс-подбор Импульс.txt', body);
    var s = ADMIN.state;
    var to = s.emailTo || EMAIL;
    window.location.href = 'mailto:' + to + '?subject=' + encodeURIComponent('Экспресс-подбор кондиционирования ИМПУЛЬС') + '&body=' + encodeURIComponent(body);
    g('exStatus').textContent = 'Запрос подготовлен: скачан файл и открыт почтовый клиент. Если письмо не открылось — отправьте файл или вставьте текст в письмо вручную.';
  }
  window.expressSend = expressSend; /* глобальный доступ для onclick (IIFE — без экспорта функция недоступна) */

  /* ---------- Сбор данных опросного листа ---------- */
  function collect() {
    var s = ADMIN.state;
    var org = s.orgName || DEFAULTS.orgName;
    var tm = s.brandTm || DEFAULTS.brandTm;
    var lines = [org + ' • ТМ «' + tm + '»', 'Опросный лист на прецизионные кондиционеры', ''];
    document.querySelectorAll('#page-survey .section').forEach(function (sec) {
      var h2 = sec.querySelector('h2');
      if (!h2 || sec.id === 'submit-section') return;
      lines.push('=== ' + h2.innerText.trim() + ' ===');
      sec.querySelectorAll('.field').forEach(function (f) {
        var lbl = f.querySelector('label');
        var inp = f.querySelector('input, select, textarea');
        if (!lbl || !inp) return;
        if (inp.type === 'checkbox' || inp.type === 'radio') return;
        var v = fmt(inp.value);
        if (v) lines.push(lbl.innerText.trim() + ': ' + v);
      });
      sec.querySelectorAll('.checks').forEach(function (grp) {
        var picked = [];
        grp.querySelectorAll('label').forEach(function (l) {
          var cb = l.querySelector('input[type=checkbox]');
          if (!cb) return;
          var name = '';
          l.childNodes.forEach(function (n) { if (n.nodeType === 3) name += n.textContent; });
          name = name.trim();
          if (!name) name = l.innerText.trim();
          if (cb.checked) {
            picked.push('☑ ' + name);
            var inner = l.querySelector('input[type=text]');
            if (inner && fmt(inner.value)) picked[picked.length - 1] += ' — ' + fmt(inner.value);
          }
        });
        if (picked.length) lines.push(picked.join('\n'));
      });
      lines.push('');
    });
    return lines.join('\n');
  }

  function downloadText(filename, text) {
    var blob = new Blob(['\ufeff' + text], { type: 'text/plain;charset=utf-8' });
    var a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    setTimeout(function () { URL.revokeObjectURL(a.href); }, 5000);
  }

  document.getElementById('sendBtn').addEventListener('click', function () {
    var body = collect();
    if (!body.replace(/\s/g, '').length) {
      document.getElementById('sendStatus').textContent = 'Лист пуст — заполните хотя бы одно поле перед отправкой.';
      return;
    }
    var s = ADMIN.state;
    var proj = document.querySelector('#page-survey input[type=text]');
    var projTxt = proj && fmt(proj.value) ? ' — ' + fmt(proj.value) : '';
    var subject = (s.subject || DEFAULTS.subject) + projTxt;
    var to = s.emailTo || EMAIL;
    downloadText('Опросный лист Импульс.txt', body);
    var url = 'mailto:' + to +
      '?subject=' + encodeURIComponent(subject) +
      '&body=' + encodeURIComponent(body);
    window.location.href = url;
    document.getElementById('sendStatus').textContent = 'Скачан файл «Опросный лист Импульс.txt» с заполненными данными. Если письмо открылось пустым — прикрепите этот файл к письму или вставьте скопированный текст.';
  });

  document.getElementById('copyBtn').addEventListener('click', function () {
    var body = collect();
    if (!body.replace(/\s/g, '').length) {
      document.getElementById('sendStatus').textContent = 'Лист пуст — заполните хотя бы одно поле.';
      return;
    }
    function ok() { document.getElementById('sendStatus').textContent = 'Текст скопирован — вставьте его в письмо (Ctrl+V).'; }
    function fail() { document.getElementById('sendStatus').textContent = 'Не удалось скопировать автоматически: нажмите «Отправить» — скачается файл с текстом листа, из него можно скопировать вручную.'; }
    function fallback() {
      var ta = document.createElement('textarea');
      ta.value = body;
      document.body.appendChild(ta);
      ta.select();
      try { document.execCommand('copy'); ok(); } catch (e) { fail(); }
      document.body.removeChild(ta);
    }
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(body).then(ok, fallback);
    } else { fallback(); }
  });

  function extractContact() {
    var out = { project: '', name: '', phone: '', email: '' };
    document.querySelectorAll('#page-survey .field').forEach(function (f) {
      var lbl = f.querySelector('label');
      var inp = f.querySelector('input');
      if (!lbl || !inp) return;
      var t = lbl.textContent.trim();
      if (t.indexOf('Название проекта') === 0 && !out.project) out.project = fmt(inp.value);
      if (t.indexOf('Контактное лицо') === 0) out.name = fmt(inp.value);
      if (t.indexOf('Телефон') === 0 && !out.phone) out.phone = fmt(inp.value);
      if (t.indexOf('E-mail') === 0 && !out.email) out.email = fmt(inp.value);
    });
    return out;
  }

  document.getElementById('b24Btn').addEventListener('click', function () {
    var s = ADMIN.state;
    var hook = (s.b24Webhook || '').trim();
    var st = document.getElementById('sendStatus');
    if (!hook) {
      st.textContent = 'Не задан URL вебхука Битрикс24 — задайте его в панели (⚙ Панель → Битрикс24) и сохраните настройки.';
      return;
    }
    var body = collect();
    if (!body.replace(/\s/g, '').length) {
      st.textContent = 'Лист пуст — заполните хотя бы одно поле перед отправкой.';
      return;
    }
    var c = extractContact();
    var calcNo = (s.calcNo || 1); s.calcNo = calcNo + 1; ADMIN.save();
    var fields = {
      TITLE: 'Опросный лист «Импульс» №' + calcNo + (c.project ? ' — ' + c.project : ''),
      COMMENTS: 'Расчёт №' + calcNo + ' от ' + new Date().toLocaleDateString('ru-RU') + '\n\n' + body,
      OPENED: 'Y',
      SOURCE_ID: 'WEB'
    };
    if (c.name) fields.NAME = c.name;
    if (c.phone) fields.PHONE = [{ VALUE: c.phone, VALUE_TYPE: 'WORK' }];
    if (c.email) fields.EMAIL = [{ VALUE: c.email, VALUE_TYPE: 'WORK' }];
    if (s.b24User) { var uid = parseInt(s.b24User, 10); if (uid) fields.ASSIGNED_BY_ID = uid; }
    st.textContent = 'Отправляю в Битрикс24…';
    fetch(hook.replace(/\/+$/, '') + '/crm.lead.add.json', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ fields: fields })
    }).then(function (r) { return r.json(); }).then(function (j) {
      if (j && j.result) {
        st.textContent = 'Готово: в Битрикс24 создан лид ID ' + j.result + '. Проверьте CRM → Лиды.';
      } else {
        st.textContent = 'Битрикс24 ответил ошибкой: ' + ((j && (j.error_description || j.error)) || 'неизвестная') + '. Проверьте URL вебхука и права CRM.';
      }
    }).catch(function () {
      st.textContent = 'Браузер заблокировал запрос (обычно это CORS при открытии файла локально). Данные не потерялись: при кнопке «Отправить» TXT скачивается. Надёжный путь — разместить сайт на хостинге с HTTPS или отправлять через серверный прокси-скрипт.';
    });
  });

  document.getElementById('pdfBtn').addEventListener('click', function () {
    document.getElementById('sendStatus').textContent = 'Откроется окно печати — в диалоге выберите «Сохранить как PDF» в качестве принтера.';
    window.print();
  });

  /* ---------- Подбор модели ---------- */
  var MODELS = [
    { id: 'Импульс Квант-003 (split)', series: 'P', base: '003', kw: 3.9, air: 700, volt: '220' },
    { id: 'Импульс Квант-007 (split)', series: 'P', base: '007', kw: 8.6, air: 1200, volt: '220' },
    { id: 'Импульс Квант-012 (split)', series: 'P', base: '012', kw: 12.8, air: 2400, volt: '380' },
    { id: 'Импульс Квант-003 (integrated)', series: 'P', base: '003i', kw: 3.7, air: 700, volt: '220' },
    { id: 'Импульс Струна-12', series: 'IR', base: '012', kw: 12.6, air: 2850, volt: '380' },
    { id: 'Импульс Струна-25', series: 'IR', base: '025', kw: 25.6, air: 5080, volt: '380' },
    { id: 'Импульс Струна-30', series: 'IR', base: '030', kw: 30.6, air: 5250, volt: '380' },
    { id: 'Импульс Струна-40', series: 'IR', base: '040', kw: 42.9, air: 8580, volt: '380' },
    { id: 'Импульс Струна-50', series: 'IR', base: '050', kw: 51.1, air: 10600, volt: '380' },
    { id: 'Импульс Струна-60', series: 'IR', base: '060', kw: 63.0, air: 11600, volt: '380' },
    { id: 'Импульс Фотон-05', series: 'S', base: '005', kw: 5.6, air: 2000, volt: '220' },
    { id: 'Импульс Фотон-07', series: 'S', base: '007', kw: 7.6, air: 2300, volt: '220' },
    { id: 'Импульс Фотон-12', series: 'S', base: '012', kw: 12.6, air: 3200, volt: '380' },
    { id: 'Импульс Фотон-17', series: 'S', base: '017', kw: 17.2, air: 5000, volt: '380' },
    { id: 'Импульс Фотон-20', series: 'S', base: '020', kw: 20.5, air: 5500, volt: '380' },
    { id: 'Импульс Бозон-25', series: 'L', base: '025', kw: 27.1, air: 8550, volt: '380' },
    { id: 'Импульс Бозон-30', series: 'L', base: '030', kw: 30.6, air: 9550, volt: '380' },
    { id: 'Импульс Бозон-35', series: 'L', base: '035', kw: 36.3, air: 11100, volt: '380' },
    { id: 'Импульс Бозон-40', series: 'L', base: '040', kw: 41.2, air: 12100, volt: '380' },
    { id: 'Импульс Бозон-45', series: 'L', base: '045', kw: 45.3, air: 12550, volt: '380' },
    { id: 'Импульс Бозон-50', series: 'L', base: '050', kw: 51.2, air: 13100, volt: '380' },
    { id: 'Импульс Бозон-60', series: 'L', base: '060', kw: 60.2, air: 14000, volt: '380' },
    { id: 'Импульс Бозон-65 (2 сист.)', series: 'L', base: '065', kw: 65.1, air: 18800, volt: '380' },
    { id: 'Импульс Бозон-70 (2 сист.)', series: 'L', base: '070', kw: 71.1, air: 21500, volt: '380' },
    { id: 'Импульс Бозон-80 (2 сист.)', series: 'L', base: '080', kw: 83.6, air: 23500, volt: '380' },
    { id: 'Импульс Бозон-90 (2 сист.)', series: 'L', base: '090', kw: 92.1, air: 25500, volt: '380' },
    { id: 'Импульс Бозон-100 (2 сист.)', series: 'L', base: '100', kw: 100.9, air: 27500, volt: '380' },
    { id: 'Импульс Бозон-110 (2 сист.)', series: 'L', base: '110', kw: 110.6, air: 30000, volt: '380' },
    { id: 'Импульс Бозон-120 (2 сист.)', series: 'L', base: '120', kw: 120.1, air: 32000, volt: '380' }
  ];

  /* ---------- Буклеты товаров ---------- */
  var BLT_SERIES = {
    P: {
      title: 'Импульс Квант — стыкуемые в стойку 19″ (3,7–12,8 кВт)',
      desc: 'Модули для установки в серверную стойку: точечное охлаждение рядом с оборудованием для edge-ЦОД и стоечных кластеров. Исполнения: split (с выносным конденсатором FA…APM) и интегрированное (всё внутри стойки, без наружного блока).',
      nom: 'Номинальные условия в Excel не указаны.',
      feats: ['Хладагент R410A', 'Split-исполнение с наружным блоком FA…APM или integrated без отдельного наружного блока', 'Точные технические параметры — в таблице модели по Excel'],
      opts: ['Дополнительные опции в Excel не указаны.'],
      ranges: 'Питание по Excel зависит от исполнения: 208–240V~/50/60Hz или 380–415V~/50/60Hz. Иные рабочие диапазоны в Excel не указаны.',
      ctrl: 'Параметры управления в Excel не указаны.',
      note: 'Точные значения максимального тока / FLA приведены в таблице модели. Сечения кабелей и параметры защиты в Excel не указаны.'
    },
    IR: {
      title: 'Импульс Струна — межрядные (In-row), 12,6–63 кВт',
      desc: 'Устанавливаются непосредственно в ряду стоек: короткий путь воздуха от горячего коридора, точечное охлаждение. Ширина 300/600 мм, высота 2000 мм.',
      nom: 'Номинальные условия в Excel не указаны.',
      feats: ['Хладагент R410A', 'Точные технические параметры, включая FLA и наружные блоки, приведены по каждой модели в таблицах Excel'],
      opts: ['Дополнительные опции в Excel не указаны.'],
      ranges: 'Питание всех моделей по Excel: 380V/3N~/50Hz. Температурные диапазоны и высота установки в Excel не указаны.',
      ctrl: 'Параметры управления в Excel не указаны.',
      note: 'Значения максимального тока / FLA взяты из Excel. Сечения кабелей и параметры защиты в Excel не указаны.'
    },
    S: {
      title: 'Импульс Фотон — малые помещения, 5,6–20,5 кВт',
      desc: 'Шкафные кондиционеры для серверных и электрощитовых малой ёмкости: узкие габариты, верхняя или нижняя раздача воздуха.',
      nom: 'Номинальные условия и SHR в Excel не указаны.',
      feats: ['Хладагент R410A', 'Точные технические параметры, включая нагрев, увлажнение, питание и FLA, приведены по каждой модели в таблицах Excel'],
      opts: ['Дополнительные опции в Excel не указаны.'],
      ranges: 'Питание по Excel: Фотон-05/07 — 220V~/50Hz; Фотон-12/17/20 — 380V/3N~/50Hz. Температурные диапазоны и сечения кабелей в Excel не указаны.',
      ctrl: 'Параметры управления в Excel не указаны.',
      note: 'Значения питания и максимального тока / FLA внутренних блоков, а также модель, масса и габариты наружных блоков взяты из Excel. Кабельные сечения и электропитание наружных блоков в Excel не указаны.'
    },
    L: {
      title: 'Импульс Бозон — большие помещения, 27–120 кВт',
      desc: 'Прецизионные кондиционеры для машинных залов ЦОД: корпус 900/1100/1800/2226 мм, одно- и двухсистемные исполнения (два независимых контура в одном корпусе), наружные блоки серии FA.',
      nom: 'Возвратный воздух 24 °C / 50 % RH, снаружи 35 °C.',
      feats: ['Хладагент R410A', 'Точные технические параметры, включая FLA, габариты и массу, приведены по каждой модели в таблицах Excel'],
      opts: ['Дополнительные опции в Excel не указаны.'],
      ranges: 'Питание всех моделей по Excel: 380V/3N~/50Hz. Температурные диапазоны, высота установки и сечения кабелей в Excel не указаны.',
      ctrl: 'Параметры управления в Excel не указаны.',
      note: 'Значения максимального тока / FLA, масса и габариты внутренних и наружных блоков взяты из Excel. Конструкция компрессора, кабельные сечения и дополнительные параметры в Excel не указаны.'
    }
  };
  var BLT_MODELS = {
    'Импульс Квант-003 (split)': { series: 'P', base: '003 (split)', kw: "3,9", air: "700", volt: "208-240 В~ / 50/60 Гц", heat: "1,2", hum: "-", mass: "31", dims: "440×828×266 (6U)", fla: "13.9", sens: "Не указано в Excel", fans: "Не указано в Excel", comp: "Не указано в Excel", out: "FA006APM", outMass: "35", outDims: "800×395×632", outPow: "Не указано в Excel", outFla: "Не указано в Excel" },
    'Импульс Квант-007 (split)': { series: 'P', base: '007 (split)', kw: "8,6", air: "1200", volt: "208-240 В~ / 50/60 Гц", heat: "2,4", hum: "-", mass: "52", dims: "440×828×445 (10U)", fla: "21.6", sens: "Не указано в Excel", fans: "Не указано в Excel", comp: "Не указано в Excel", out: "FA012APM", outMass: "50", outDims: "800×420×790", outPow: "Не указано в Excel", outFla: "Не указано в Excel" },
    'Импульс Квант-012 (split)': { series: 'P', base: '012 (split)', kw: "12,8", air: "2400", volt: "380-415 В~ / 50/60 Гц", heat: "2,4", hum: "-", mass: "70", dims: "440×828×533 (12U)", fla: "18", sens: "Не указано в Excel", fans: "Не указано в Excel", comp: "Не указано в Excel", out: "FA018APM", outMass: "77", outDims: "800×420×1240", outPow: "Не указано в Excel", outFla: "Не указано в Excel" },
    'Импульс Квант-003 (integrated)': { series: 'P', base: '003 (integ.)', kw: "3,7", air: "700", volt: "208-240 В~ / 50/60 Гц", heat: "1,2", hum: "-", mass: "45", dims: "440×900×351 (8U)", fla: "13.6", sens: "Не указано в Excel", fans: "Не указано в Excel", comp: "Не указано в Excel", out: "No separate outdoor unit", outMass: "-", outDims: "-" , outPow: "Не указано в Excel", outFla: "Не указано в Excel"},
    'Импульс Струна-12': { series: 'IR', base: '012', kw: "12,6", air: "2850", volt: "380V/3N~ / 50 Гц", heat: "3", hum: "3", mass: "200", dims: "300×1200×2000", fla: "Охлаждение 19.0 / Температура и влажность 22.9", sens: "Не указано в Excel", fans: "Не указано в Excel", comp: "Не указано в Excel", out: "Conventional FA020APN；Centralized FA046AVN", outMass: "Conventional 49；Centralized 140", outDims: "Conventional 930×385×1257；Centralized 1098×1098×1684" , outPow: "Не указано в Excel", outFla: "Не указано в Excel"},
    'Импульс Струна-25': { series: 'IR', base: '025', kw: "25,6", air: "5080", volt: "380V/3N~ / 50 Гц", heat: "4,5", hum: "3", mass: "225", dims: "300×1200×2000", fla: "23.2 / 27.9", sens: "Не указано в Excel", fans: "Не указано в Excel", comp: "Не указано в Excel", out: "FA040APN；FA058AVN", outMass: "135；150", outDims: "1376×980×738；1098×1098×1684" , outPow: "Не указано в Excel", outFla: "Не указано в Excel"},
    'Импульс Струна-30': { series: 'IR', base: '030', kw: "30,6", air: "5250", volt: "380V/3N~ / 50 Гц", heat: "4,5", hum: "3", mass: "235", dims: "300×1200×2000", fla: "29.2 / 34.0", sens: "Не указано в Excel", fans: "Не указано в Excel", comp: "Не указано в Excel", out: "FA046APN；FA068AVN", outMass: "139；166", outDims: "1576×1274×748；1098×1098×1774" , outPow: "Не указано в Excel", outFla: "Не указано в Excel"},
    'Импульс Струна-40': { series: 'IR', base: '040', kw: "42,9", air: "8580", volt: "380V/3N~ / 50 Гц", heat: "6", hum: "3", mass: "305", dims: "600×1200×2000", fla: "30.1 / 37.6", sens: "Не указано в Excel", fans: "Не указано в Excel", comp: "Не указано в Excel", out: "FA058APN；FA078AVN", outMass: "150；176", outDims: "1776×1274×748；1098×1098×1774" , outPow: "Не указано в Excel", outFla: "Не указано в Excel"},
    'Импульс Струна-50': { series: 'IR', base: '050', kw: "51,1", air: "10600", volt: "380V/3N~ / 50 Гц", heat: "6,5", hum: "3", mass: "335", dims: "600×1200×2000", fla: "34.8 / 42.0", sens: "Не указано в Excel", fans: "Не указано в Excel", comp: "Не указано в Excel", out: "FA078APN；FA090AVN", outMass: "176；186", outDims: "2176×1274×738；1298×1098×1774" , outPow: "Не указано в Excel", outFla: "Не указано в Excel"},
    'Импульс Струна-60': { series: 'IR', base: '060', kw: "63", air: "11600", volt: "380V/3N~ / 50 Гц", heat: "6,5", hum: "3", mass: "350", dims: "600×1200×2000", fla: "43.8 / 51.0", sens: "Не указано в Excel", fans: "Не указано в Excel", comp: "Не указано в Excel", out: "FA090APN；FA098AVN", outMass: "185；196", outDims: "2376×1274×748；1298×1098×1774" , outPow: "Не указано в Excel", outFla: "Не указано в Excel"},
    'Импульс Фотон-05': { series: 'S', base: '005', kw: "5,6", air: "2000", volt: "220 В~ / 50 Гц", heat: "3", hum: "3", mass: "60", dims: "520×420×1748", fla: "Охлаждение 10.8 / Температура и влажность 23", sens: "Не указано в Excel", fans: "Не указано в Excel", comp: "Не указано в Excel", out: "FA008APN", outMass: "28", outDims: "840×285×610" , outPow: "Не указано в Excel", outFla: "Не указано в Excel"},
    'Импульс Фотон-07': { series: 'S', base: '007', kw: "7,6", air: "2300", volt: "220 В~ / 50 Гц", heat: "3", hum: "3", mass: "64", dims: "520×420×1748", fla: "15 / 25", sens: "Не указано в Excel", fans: "Не указано в Excel", comp: "Не указано в Excel", out: "FA012APN", outMass: "32", outDims: "830×310×720" , outPow: "Не указано в Excel", outFla: "Не указано в Excel"},
    'Импульс Фотон-12': { series: 'S', base: '012', kw: "12,6", air: "3200", volt: "380V/3N~ / 50 Гц", heat: "3", hum: "3", mass: "99", dims: "600×520×1798", fla: "10.9 / 22", sens: "Не указано в Excel", fans: "Не указано в Excel", comp: "Не указано в Excel", out: "FA020APN", outMass: "49", outDims: "930×385×1257" , outPow: "Не указано в Excel", outFla: "Не указано в Excel"},
    'Импульс Фотон-17': { series: 'S', base: '017', kw: "17,2", air: "5000", volt: "380V/3N~ / 50 Гц", heat: "6", hum: "3", mass: "120", dims: "700×700×1898", fla: "14.2 / 25", sens: "Не указано в Excel", fans: "Не указано в Excel", comp: "Не указано в Excel", out: "FA025APN", outMass: "88", outDims: "1050×400×1560" , outPow: "Не указано в Excel", outFla: "Не указано в Excel"},
    'Импульс Фотон-20': { series: 'S', base: '020', kw: "20,5", air: "5500", volt: "380V/3N~ / 50 Гц", heat: "6", hum: "3", mass: "128", dims: "700×700×1898", fla: "14.8 / 26", sens: "Не указано в Excel", fans: "Не указано в Excel", comp: "Не указано в Excel", out: "FA030APN", outMass: "88", outDims: "1050×400×1560" , outPow: "Не указано в Excel", outFla: "Не указано в Excel"},
    'Импульс Бозон-25': { series: 'L', base: '025', kw: "27,1", air: "8550", volt: "380V/3N~ / 50 Гц", heat: "6", hum: "5", mass: "320", dims: "900×995×1975", fla: "36.5", sens: "Не указано в Excel", fans: "Не указано в Excel", comp: "Не указано в Excel", out: "FA035APN", outMass: "126", outDims: "1376×980×738" , outPow: "Не указано в Excel", outFla: "Не указано в Excel"},
    'Импульс Бозон-30': { series: 'L', base: '030', kw: "30,6", air: "9550", volt: "380V/3N~ / 50 Гц", heat: "6", hum: "5", mass: "325", dims: "900×995×1975", fla: "40.8", sens: "Не указано в Excel", fans: "Не указано в Excel", comp: "Не указано в Excel", out: "FA040APN", outMass: "135", outDims: "1376×980×738" , outPow: "Не указано в Excel", outFla: "Не указано в Excel"},
    'Импульс Бозон-35': { series: 'L', base: '035', kw: "36,3", air: "11100", volt: "380V/3N~ / 50 Гц", heat: "6", hum: "5", mass: "350", dims: "900×995×1975", fla: "41.6", sens: "Не указано в Excel", fans: "Не указано в Excel", comp: "Не указано в Excel", out: "FA050APN", outMass: "140", outDims: "1576×1274×748" , outPow: "Не указано в Excel", outFla: "Не указано в Excel"},
    'Импульс Бозон-40': { series: 'L', base: '040', kw: "41,2", air: "12100", volt: "380V/3N~ / 50 Гц", heat: "9", hum: "10", mass: "370", dims: "900×995×1975", fla: "45.7", sens: "Не указано в Excel", fans: "Не указано в Excel", comp: "Не указано в Excel", out: "FA058APN", outMass: "150", outDims: "1776×1274×748" , outPow: "Не указано в Excel", outFla: "Не указано в Excel"},
    'Импульс Бозон-45': { series: 'L', base: '045', kw: "45,3", air: "12550", volt: "380V/3N~ / 50 Гц", heat: "9", hum: "10", mass: "370", dims: "900×995×1975", fla: "50", sens: "Не указано в Excel", fans: "Не указано в Excel", comp: "Не указано в Excel", out: "FA068APN", outMass: "166", outDims: "1976×1274×738" , outPow: "Не указано в Excel", outFla: "Не указано в Excel"},
    'Импульс Бозон-50': { series: 'L', base: '050', kw: "51,2", air: "13100", volt: "380V/3N~ / 50 Гц", heat: "9", hum: "10", mass: "470", dims: "1100×995×1975", fla: "54.5", sens: "Не указано в Excel", fans: "Не указано в Excel", comp: "Не указано в Excel", out: "FA068APN", outMass: "166", outDims: "1976×1274×738" , outPow: "Не указано в Excel", outFla: "Не указано в Excel"},
    'Импульс Бозон-60': { series: 'L', base: '060', kw: "60,2", air: "14000", volt: "380V/3N~ / 50 Гц", heat: "9", hum: "10", mass: "470", dims: "1100×995×1975", fla: "64.6", sens: "Не указано в Excel", fans: "Не указано в Excel", comp: "Не указано в Excel", out: "FA090APN", outMass: "185", outDims: "2576×1274×748" , outPow: "Не указано в Excel", outFla: "Не указано в Excel"},
    'Импульс Бозон-65 (2 сист.)': { series: 'L', base: '065', kw: "65,1", air: "18800", volt: "380V/3N~ / 50 Гц", heat: "9", hum: "10", mass: "688", dims: "1800×995×1975", fla: "61", sens: "Не указано в Excel", fans: "Не указано в Excel", comp: "Не указано в Excel", out: "FA090DPN", outMass: "220", outDims: "2407×1273×885" , outPow: "Не указано в Excel", outFla: "Не указано в Excel"},
    'Импульс Бозон-70 (2 сист.)': { series: 'L', base: '070', kw: "71,1", air: "21500", volt: "380V/3N~ / 50 Гц", heat: "9", hum: "10", mass: "718", dims: "1800×995×1975", fla: "63.9", sens: "Не указано в Excel", fans: "Не указано в Excel", comp: "Не указано в Excel", out: "FA050APN×2", outMass: "140×2", outDims: "(1607×1273×685)×2" , outPow: "Не указано в Excel", outFla: "Не указано в Excel"},
    'Импульс Бозон-80 (2 сист.)': { series: 'L', base: '080', kw: "83,6", air: "23500", volt: "380V/3N~ / 50 Гц", heat: "12", hum: "12", mass: "768", dims: "1800×995×1975", fla: "77.2", sens: "Не указано в Excel", fans: "Не указано в Excel", comp: "Не указано в Excel", out: "FA058APN×2", outMass: "140×2", outDims: "(1607×1273×685)×2" , outPow: "Не указано в Excel", outFla: "Не указано в Excel"},
    'Импульс Бозон-90 (2 сист.)': { series: 'L', base: '090', kw: "92,1", air: "25500", volt: "380V/3N~ / 50 Гц", heat: "12", hum: "12", mass: "822", dims: "2260×990×1975", fla: "82.6", sens: "Не указано в Excel", fans: "Не указано в Excel", comp: "Не указано в Excel", out: "FA068APN×2", outMass: "150×2", outDims: "(1907×1273×889)×2" , outPow: "Не указано в Excel", outFla: "Не указано в Excel"},
    'Импульс Бозон-100 (2 сист.)': { series: 'L', base: '100', kw: "100,9", air: "27500", volt: "380V/3N~ / 50 Гц", heat: "12", hum: "12", mass: "888", dims: "2260×990×1975", fla: "87.2", sens: "Не указано в Excel", fans: "Не указано в Excel", comp: "Не указано в Excel", out: "FA068APN×2", outMass: "150×2", outDims: "(1907×1273×889)×2" , outPow: "Не указано в Excel", outFla: "Не указано в Excel"},
    'Импульс Бозон-110 (2 сист.)': { series: 'L', base: '110', kw: "110,6", air: "30000", volt: "380V/3N~ / 50 Гц", heat: "12", hum: "12", mass: "970", dims: "2260×990×1975", fla: "93.3", sens: "Не указано в Excel", fans: "Не указано в Excel", comp: "Не указано в Excel", out: "FA078APN×2", outMass: "150×2", outDims: "(1907×1273×880)×2" , outPow: "Не указано в Excel", outFla: "Не указано в Excel"},
    'Импульс Бозон-120 (2 сист.)': { series: 'L', base: '120', kw: "120,1", air: "32000", volt: "380V/3N~ / 50 Гц", heat: "12", hum: "12", mass: "1055", dims: "2260×990×1975", fla: "99.7", sens: "Не указано в Excel", fans: "Не указано в Excel", comp: "Не указано в Excel", out: "FA090APN×2", outMass: "150×2", outDims: "(2407×1273×885)×2" , outPow: "Не указано в Excel", outFla: "Не указано в Excel"}
  };

  function bltPhotoHtml(md, id) {
    var key = md.series + (md.series === 'L' && id.indexOf('2 сист') >= 0 ? '2' : '1');
    var ph = null;
    try { ph = document.getElementById('imp-photo-' + key); } catch (e) {}
    if (!ph || !ph.getAttribute('src')) return '';
    return '<div style="text-align:center;margin:10px 0 8px;">'
      + '<img src="' + ph.getAttribute('src') + '" alt="Фото изделия: ' + id + '" '
      + 'style="display:inline-block;max-width:118mm;max-height:70mm;border:1px solid #ccc;border-radius:6px;padding:5px;background:#fff;">'
      + '<div style="font-size:9px;color:#777;margin-top:3px;">Фото:  Precision Cooling ()</div>'
      + '</div>';
  }

  function openBooklet(id) {
    var md = BLT_MODELS[id];
    if (!md) return;
    var s = BLT_SERIES[md.series];
    var t = new Date().toLocaleDateString('ru-RU');
    function li(a) { return a.map(function (x) { return '<li>' + x + '</li>'; }).join(''); }
    function tr(k, v) { return '<tr><td class="k">' + k + '</td><td>' + v + '</td></tr>'; }
    var H = '<!DOCTYPE html><html lang="ru"><head><meta charset="utf-8"><title>Буклет: ' + id + '</title><style>'
      + 'body{font-family:Arial,Helvetica,sans-serif;color:#1a1a1a;margin:0;padding:10mm 0;}'
      + '@page{size:A4;margin:12mm;}'
      + '.blt{width:186mm;margin:0 auto;}'
      + '@media print{body{padding:0}.blt{width:100%}.noprint{display:none}}'
      + 'header{border-bottom:2px solid #0a3d6b;padding-bottom:6px;margin-bottom:12px;}'
      + '.brand{font-size:11px;letter-spacing:1px;color:#0a3d6b;text-transform:uppercase;font-weight:bold;}'
      + '.co{font-size:10px;color:#555;}'
      + 'h1{font-size:24px;margin:10px 0 2px;color:#0a3d6b;}'
      + '.sub{font-size:11px;color:#555;margin-bottom:10px;}'
      + 'h2{font-size:14px;color:#0a3d6b;border-bottom:1px solid #ccc;margin:14px 0 5px;padding-bottom:2px;}'
      + 'table{border-collapse:collapse;width:100%;font-size:11.5px;}'
      + 'td{border:1px solid #bbb;padding:4px 7px;vertical-align:top;}'
      + 'td.k{width:38%;background:#f2f6fa;font-weight:bold;}'
      + 'ul{margin:4px 0;padding-left:20px;font-size:11.5px;} li{margin:2px 0;}'
      + '.note{font-size:10.5px;color:#444;margin-top:10px;border-top:1px solid #ccc;padding-top:5px;}'
      + '.btnrow{text-align:center;margin:12px 0;}'
      + 'button.p{padding:8px 22px;font-size:14px;background:#0a3d6b;color:#fff;border:none;cursor:pointer;border-radius:4px;}'
      + '</style></head><body><div class="blt">'
      + '<header><div class="brand">ИМПУЛЬС · Прецизионное кондиционирование</div><div class="co">ООО «Системотехника» · ТМ «Импульс» на базе </div></header>'
      + '<h1>' + id + '</h1>'
      + (window.impulStockOf ? (function(){ var st = window.impulStockOf(id); return st ? '<div class="sub">Срок поставки: ' + st + '</div>' : ''; })() : '')
      + '<div class="sub">' + s.title + ' · база  ' + md.base + ' · буклет сформирован ' + t + '</div>'
      + bltPhotoHtml(md, id) + '<p style="font-size:12px;">' + s.desc + '</p>'
      + '<h2>Основные характеристики</h2><table>'
      + tr('Полная холодопроизводительность', md.kw + ' кВт')
      + tr('Явная холодопроизводительность', md.sens)
      + tr('Расход воздуха', md.air + ' м³/ч')
      + tr('Нагрев', md.heat + ' кВт')
      + tr('Увлажнение', md.hum + ' кг/ч')
      + tr('Питание', md.volt)
      + tr('Ток (FLA / макс.)', md.fla)
      + tr('Компрессор', md.comp)
      + tr('Вентиляторы', md.fans)
      + tr('Хладагент', 'R410A')
      + tr('Габариты Ш×Г×В, мм', md.dims)
      + tr('Масса', md.mass + ' кг')
      + '</table>';
    if (md.out && md.out !== '—') {
      H += '<h2>Наружный блок</h2><table>'
        + tr('Модель (номинальные условия)', md.out)
        + (md.outMass ? tr('Масса', md.outMass + ' кг') : '')
        + (md.outDims ? tr('Габариты Ш×Г×В, мм', md.outDims) : '')
        + (md.outPow ? tr('Питание и режим', md.outPow) : '')
        + (md.outFla ? tr('Ток (FLA)', md.outFla + ' А') : '')
        + '</table>';
    }
    H += '<h2>Режимы, условия, управление</h2><table>'
      + tr('Номинальные условия', s.nom)
      + tr('Рабочая среда', s.ranges)
      + tr('Управление', s.ctrl)
      + '</table>'
      + '<h2>Особенности серии</h2><ul>' + li(s.feats) + '</ul>'
      + '<h2>Опции</h2><ul>' + li(s.opts) + '</ul>'
      + (s.note ? '<p class="note">' + s.note + '</p>' : '')
      + '<p class="note">Данные носят справочный характер и приведены по каталогу и руководствам ; окончательную конфигурацию подтверждает ООО «Системотехника» при подборе. Для точного подбора заполните опросный лист на сайте.</p>'
      + '<div class="btnrow noprint"><button class="p" onclick="window.print()">Печать / Сохранить в PDF</button></div>'
      + '</div></body></html>';
    var w = window.open('', '_blank');
    if (!w) { alert('Браузер заблокировал всплывающее окно — разрешите его для этого сайта.'); return; }
    w.document.open(); w.document.write(H); w.document.close();
  }

  (function () {
    var bltStyle = document.createElement('style');
    bltStyle.textContent = '.blt-btn{margin-top:3px;padding:1px 8px;font-size:11px;cursor:pointer;border:1px solid #0a3d6b;background:#fff;color:#0a3d6b;border-radius:3px;} .blt-btn:hover{background:#0a3d6b;color:#fff;}'
      + ' .booklet-hint{font-size:11px;color:#666;margin-top:6px;}';
    document.head.appendChild(bltStyle);
    var tables = document.querySelectorAll('.series-block table');
    Array.prototype.forEach.call(tables, function (tb) {
      Array.prototype.forEach.call(tb.querySelectorAll('tr'), function (r) {
        var td = r.querySelector('td');
        if (!td) return;
        var name = (td.childNodes[0] && td.childNodes[0].textContent ? td.childNodes[0].textContent : td.textContent).trim();
        if (!BLT_MODELS[name]) return;
        var b = document.createElement('button');
        b.type = 'button';
        b.className = 'blt-btn';
        b.textContent = 'Буклет';
        b.addEventListener('click', function () { openBooklet(name); });
        td.appendChild(document.createElement('br'));
        td.appendChild(b);
      });
    });
  })();

  /* ---------- Адаптив: таблицы в скролл-обёртку ---------- */
  (function () {
    function wrapTables() {
      Array.prototype.forEach.call(document.querySelectorAll('.site-page table'), function (tb) {
        if (!tb.parentNode) return;
        if (tb.closest && tb.closest('.table-wrap')) return;
        var d = document.createElement('div');
        d.className = 'table-wrap';
        tb.parentNode.insertBefore(d, tb);
        d.appendChild(tb);
        var cols = (tb.rows && tb.rows[0] && tb.rows[0].cells.length) || 0;
        if (cols >= 5) tb.classList.add('tbl-wide');
      });
    }
    wrapTables();
    var wt = null;
    var mo = new MutationObserver(function () {
      if (wt) return;
      wt = setTimeout(function () { wt = null; wrapTables(); }, 150);
    });
    mo.observe(document.body, { childList: true, subtree: true });
  })();


  var lastSel = null;
  var lastSelRows = null;
  var lastSelMeta = null;
  var lastSelMarks = null;

  function doSelect() {
    var res = document.getElementById('selResult');
    var warns = [];
    res.style.display = '';
    function readNumber(id) {
      var raw = document.getElementById(id).value.trim();
      return raw === '' ? NaN : Number(raw);
    }
    var q = readNumber('selLoad');
    var rowsEl = document.getElementById('selRows');
    var bestEl = document.getElementById('selBest');
    var reqEl = document.getElementById('selReq');
    var warnEl = document.getElementById('selWarnings');
    document.getElementById('selToSurvey').style.display = 'none';
    lastSel = null;
    lastSelRows = null;
    lastSelMeta = null;
    lastSelMarks = null;
    document.getElementById('selPdfBtn').style.display = 'none';
    var shr = readNumber('selShr');
    var temp = readNumber('selTemp');
    var hum = readNumber('selHum');
    var marginPct = readNumber('selMargin');
    var dt = readNumber('selDt');
    var invalid = [];
    if (!isFinite(q) || q <= 0) invalid.push('тепловая нагрузка — укажите значение больше 0 кВт');
    if (!isFinite(shr) || shr <= 0 || shr > 1) invalid.push('явная доля тепла — значение должно быть больше 0 и не более 1');
    if (!isFinite(temp)) invalid.push('целевая температура — укажите число в °C');
    if (!isFinite(hum) || hum < 0 || hum > 100) invalid.push('целевая влажность — допустимо от 0 до 100 % RH');
    if (!isFinite(marginPct) || marginPct < 0) invalid.push('запас по мощности — укажите неотрицательное число');
    if (!isFinite(dt) || dt < 3 || dt > 16) invalid.push('перепад воздуха Δt — допустимо от 3 до 16 K');
    if (invalid.length) {
      warnEl.innerHTML = '<div class="warn">Расчёт не выполнен. Проверьте поля: ' + invalid.join('; ') + '.</div>';
      rowsEl.innerHTML = ''; reqEl.textContent = ''; bestEl.textContent = '';
      return;
    }
    var placement = document.getElementById('selPlacement').value;
    var red = document.getElementById('selRed').value;
    var volt = document.getElementById('selVolt').value;
    var margin = 1 + marginPct / 100;
    var qNeed = q * margin;
    var qs = q * shr;
    var airReq = qs * 2982 / dt;
    var series = placement === 'rack' ? 'P' : (placement === 'row' ? 'IR' : (q <= 20.5 ? 'S' : 'L'));
    var seriesSel = document.getElementById('selSeries').value;
    if (seriesSel) series = seriesSel;
    var markKeys = [];
    var filterParts = [];
    if (seriesSel) filterParts.push('серия: ' + { P: 'Квант', IR: 'Струна (In-row)', S: 'Фотон (шкафные)', L: 'Бозон (большие помещения)' }[seriesSel]);
    var airFlow = document.getElementById('selAirflow').value;
    if (airFlow) {
      filterParts.push('раздача: ' + { up: 'верхняя (upflow)', down: 'нижняя (downflow, фальшпол)', inrow: 'In-row', rack: 'в стойку 19″' }[airFlow]);
      markKeys.push({ up: 'Верхняя', down: 'Нижняя', inrow: 'In-row', rack: 'В стойку' }[airFlow]);
      if (airFlow === 'down' && (series === 'P' || series === 'IR')) warns.push('Нижняя раздача (фальшпол) для серий Квант и Струна не предусмотрена — фильтр противоречит серии.');
      if (airFlow === 'up' && (series === 'P' || series === 'IR')) warns.push('Верхняя раздача не предусмотрена для Квант (в стойку) и Струна (межрядная) — уточните у поставщика.');
      if (airFlow === 'inrow' && series !== 'IR') warns.push('Раздача In-row доступна только для серии Струна.');
      if (airFlow === 'rack' && series !== 'P') warns.push('Установка в стойку 19″ — только серия Квант.');
    }
    var optMarks = [];
    document.querySelectorAll('#selOpts label input').forEach(function (cb) { if (cb.checked) optMarks.push(cb.parentElement.innerText.trim()); });
    if (optMarks.length) {
      filterParts.push('опции: ' + optMarks.join(', '));
      markKeys = markKeys.concat(optMarks);
      warns.push('Выбраны опции (' + optMarks.join(', ') + ') — наличие по конкретной модели подтверждает поставщик; отметки перенесены в раздел 6 опросного листа.');
    }
    var protoMarks = [];
    document.querySelectorAll('#selProto label input').forEach(function (cb) { if (cb.checked) protoMarks.push(cb.parentElement.innerText.trim()); });
    if (protoMarks.length) {
      filterParts.push('протоколы: ' + protoMarks.join(', '));
      protoMarks.forEach(function (p) {
        if (p.indexOf('CAN') > -1) { if (series !== 'IR') warns.push('CAN-групповое управление (до 64 блоков) — серия Струна; для выбранной серии уточните аналог у поставщика.'); markKeys.push('CAN (серия Струна)'); }
        if (p.indexOf('Modbus RTU') > -1) { if (series === 'P' || series === 'IR') warns.push('RS485 / Modbus RTU подтверждён для серий Фотон и Бозон (у Струна — CAN); уточните у поставщика.'); markKeys.push('RS485 / Modbus RTU'); }
        if (p.indexOf('Modbus TCP') > -1) { warns.push('Modbus TCP обычно реализуется шлюзом — уточните решение у поставщика.'); markKeys.push('Modbus TCP'); }
        if (p.indexOf('SNMP') > -1) { if (series === 'P') warns.push('SNMP для серии Квант не подтверждён — уточните у поставщика.'); markKeys.push('SNMP'); }
        if (p.indexOf('BACnet') > -1) { warns.push('BACnet обычно реализуется шлюзом — уточните решение у поставщика.'); markKeys.push('BACnet (IP / MS-TP)'); }
      });
    }
    var selFilters = filterParts.join(' • ');
    lastSelMarks = markKeys;

    var nomTemp = (series === 'IR') ? 37 : 24;
    if (series === 'IR' && !(temp > 30)) warns.push('Каталожная мощность серии Струна указана при возвратном воздухе 37 °C / 24% RH. При целевых ' + temp + ' °C фактическая производительность ниже номинала — закладывайте запас или запросите диаграммы у поставщика.');
    if (series === 'S' && q < 5.6) warns.push('Нагрузка ниже минимальной модели линейки (5,6 кВт). Подбор носит ориентировочный характер.');
    if (series === 'S' && volt === '380' && q < 12.6) warns.push('Модели Фотон-05 и Фотон-07 выпускаются с питанием 220 В~. На объекте 380 В подойдут Фотон-12/Фотон-17/Фотон-20 либо питание согласуется с поставщиком.');
    if (series === 'L' && q < 27.1) warns.push('Нагрузка ниже минимальной серии Бозон (27,1 кВт) — проверьте вариант серии Фотон из нескольких блоков.');
    if (series === 'P' && q > 12.8) warns.push('Нагрузка больше мощности одного модуля  (12,8 кВт) — понадобится несколько модулей (обычно по одному на стойку).');
    if (series === 'P') warns.push(': наружные блоки рассчитаны на −15…+45 °C; для круглогодичной работы при более низких температурах нужен зимний комплект.');
    if (placement === 'row' && q > 63) warns.push('Нагрузка больше мощности одного блока Струна — в ряду понадобится несколько межрядных блоков (варианты показаны ниже).');

    var optP = ADMIN.state.optPrices || {};
    var optPsum = 0;
    markKeys.forEach(function (k) { if (optP[k] != null) optPsum += optP[k]; });
    reqEl.textContent = 'Требуемая мощность (с запасом ' + Math.round((margin - 1) * 100) + '%): ' + qNeed.toFixed(1) + ' кВт · схема: ' + red + ' · требуемый расход воздуха при Δt ' + dt + ' K: ' + Math.round(airReq) + ' м³/ч' + (optPsum > 0 ? ' · опции: +' + fmtRub(optPsum) + ' к цене блока (учтутся в корзине)' : '.');

    var cand = MODELS.filter(function (m) { return m.series === series; });
    var best = null;
    var rows = cand.map(function (m) {
      var shrNom = (m.series === 'S' || m.series === 'L') ? 0.9 : 1.0;
      var base = Math.ceil(qNeed / m.kw);
      var units = red === 'N' ? base : red === 'N+1' ? base + 1 : base * 2;
      var work = red === 'N' ? units : red === 'N+1' ? Math.max(units - 1, 0) : Math.floor(units / 2);
      var totalKw = units * m.kw;
      var guarKw = work * m.kw;
      var sensKw = guarKw * shrNom;
      var voltOk = volt === 'any' || m.volt === volt;
      var kwOk = guarKw >= qNeed;
      var sensOk = sensKw >= qs;
      var airOk = (m.air * work) >= airReq;
      var price = (ADMIN.state.prices && ADMIN.state.prices[m.id] != null) ? ADMIN.state.prices[m.id] : null;
      var status = !voltOk ? '<span class="st-bad">✗ питание</span>' : (!kwOk ? '<span class="st-bad">✗ мало мощности</span>' : (!sensOk ? '<span class="st-warn">⚠ мало явной (SHR)</span>' : (!airOk ? '<span class="st-warn">⚠ малый расход</span>' : '<span class="st-ok">✓ подходит</span>')));
      var ok = voltOk && kwOk && sensOk && airOk;
      if (ok && (best === null || totalKw < best.totalKw || (totalKw === best.totalKw && units < best.units))) best = { m: m, units: units, work: work, guarKw: guarKw, totalKw: totalKw, price: price };
      return { m: m, units: units, work: work, totalKw: totalKw, guarKw: guarKw, sensKw: sensKw, ok: ok, airOk: airOk, kwOk: kwOk, sensOk: sensOk, voltOk: voltOk, price: price, status: status };
    });

    rowsEl.innerHTML = rows.map(function (r, idx) {
      var cls = (best && r.m === best.m) ? ' class="sel-best"' : '';
      return '<tr' + cls + '><td>' + r.m.id + '</td><td>' + r.m.base + '</td><td>' + r.m.kw.toFixed(1) + '</td><td>' + r.units + '</td><td>' + r.totalKw.toFixed(1) + (r.units !== r.work ? ' (гарант. ' + r.guarKw.toFixed(1) + ')' : '') + '</td><td>' + Math.round(airReq) + ' / ' + Math.round(r.m.air * r.work) + '</td><td>' + (r.price != null ? fmtRub(r.price) : '—') + '</td><td>' + (r.price != null ? fmtRub(r.price * r.units) : '—') + '</td><td>' + r.m.volt + ' В</td><td>' + r.status + '</td><td><button class="add-cart-btn" data-cart-idx="' + idx + '" type="button">＋ в корзину</button></td></tr>';
    }).join('');

    lastSelRows = rows;
    lastSelMeta = { load: q, qNeed: qNeed, qs: qs, airReq: airReq, red: red, placement: placement, shr: shr, temp: temp, hum: hum, margin: Math.round((margin - 1) * 100), dt: dt, volt: volt, series: series, filters: selFilters };
    document.getElementById('selPdfBtn').style.display = '';

    warnEl.innerHTML = warns.map(function (w) { return '<div class="warn">' + w + '</div>'; }).join('');

    if (best) {
      var bestLine = 'Рекомендация: ' + best.m.id + ' (база  ' + best.m.base + ') — ' + best.units + ' бл. по схеме ' + red + ', суммарно ' + best.totalKw.toFixed(1) + ' кВт (гарантировано по схеме: ' + best.guarKw.toFixed(1) + ' кВт' + (best.guarKw < best.totalKw ? '' : '') + ')';
      if (best.price != null) bestLine += ', Σ по схеме: ' + fmtRub(best.price * best.units) + ' (ориентировочно, без монтажа)';
      bestEl.textContent = bestLine + '.';
      document.getElementById('selToSurvey').style.display = '';
      lastSel = { series: series, model: best.m, units: best.units, red: red, load: q, qs: qs, airReq: airReq, placement: placement };
    } else {
      bestEl.textContent = 'В серии ' + series + ' нет модели под все ограничения одновременно — измените схему резервирования, питание или повторите подбор с серией «Подобрать по расчёту» в опросном листе.';
    }
  }

  document.getElementById('selGo').addEventListener('click', doSelect);

  function escPdf(v) { return String(v).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;'); }

  function buildSelPdf() {
    var doc = document.getElementById('printDoc');
    var s = ADMIN.state;
    var org = s.orgName || 'ООО «Системотехника»';
    var meta = lastSelMeta;
    var placementNames = { rack: 'В стойку 19″', row: 'В ряду стоек (In-row)', room: 'Отдельное помещение' };
    var html = '<h1>Подбор прецизионного кондиционера «Импульс» — технические характеристики вариантов</h1>' +
      '<p class="pd-meta">' + escPdf(org) + ' • ТМ «Импульс» (платформа «ИМПУЛЬС») • дата: ' + new Date().toLocaleDateString('ru-RU') + '</p>' +
      '<table><tbody>' +
      '<tr><th>Расчётная нагрузка</th><td>' + meta.load.toFixed(1) + ' кВт (с запасом ' + meta.margin + '% → ' + meta.qNeed.toFixed(1) + ' кВт)</td></tr>' +
      '<tr><th>SHR (доля явного тепла)</th><td>' + meta.shr.toFixed(2) + ' → явная часть ' + meta.qs.toFixed(1) + ' кВт</td></tr>' +
      '<tr><th>Размещение</th><td>' + (placementNames[meta.placement] || meta.placement) + '</td></tr>' +
      '<tr><th>Серия по подбору</th><td>' + escPdf({ P: 'Квант', IR: 'Струна (In-row)', S: 'Фотон (малые помещения)', L: 'Бозон (большие помещения)' }[meta.series]) + '</td></tr>' +
      '<tr><th>Резервирование</th><td>' + meta.red + '</td></tr>' +
      '<tr><th>Целевые условия</th><td>' + meta.temp + ' °C / ' + meta.hum + ' % RH</td></tr>' +
      '<tr><th>Питание объекта</th><td>' + (meta.volt === 'any' ? 'любое' : meta.volt + ' В') + '</td></tr>' +
      '<tr><th>Требуемый расход воздуха</th><td>' + Math.round(meta.airReq) + ' м³/ч при Δt = ' + meta.dt + ' K</td></tr>' +
      (meta.filters ? '<tr><th>Дополнительные фильтры</th><td>' + escPdf(meta.filters) + '</td></tr>' : '') +
      '</tbody></table>';
    var plainStatus = function (r) { return !r.voltOk ? '✗ не подходит по питанию' : !r.kwOk ? '✗ недостаточная холодопроизводительность' : !r.sensOk ? '⚠ недостаточная явная холодопроизводительность (SHR)' : !r.airOk ? '⚠ расход воздуха ниже требуемого' : '✓ подходит'; };
    lastSelRows.forEach(function (r, idx) {
      html += '<h2>' + (idx + 1) + '. ' + escPdf(r.m.id) + ' (база  ' + escPdf(r.m.base) + ')</h2>' +
        '<table><tbody>' +
        '<tr><th>Серия</th><td>' + r.m.series + '</td></tr>' +
        '<tr><th>Номинальная холодопроизводительность блока</th><td>' + r.m.kw.toFixed(1) + ' кВт</td></tr>' +
        '<tr><th>Число блоков по схеме ' + meta.red + '</th><td>' + r.units + ' шт</td></tr>' +
        '<tr><th>Суммарная холодопроизводительность</th><td>' + r.totalKw.toFixed(1) + ' кВт' + (r.units !== r.work ? ', гарантировано по схеме: ' + r.guarKw.toFixed(1) + ' кВт' : '') + ' (покрытие нагрузки ' + (r.totalKw / meta.qNeed * 100).toFixed(0) + '% от ' + meta.qNeed.toFixed(1) + ' кВт)</td></tr>' +
        '<tr><th>Расход воздуха</th><td>' + Math.round(r.m.air) + ' м³/ч × ' + r.units + ' бл. = ' + Math.round(r.m.air * r.units) + ' м³/ч (гарантировано: ' + Math.round(r.m.air * (r.work || r.units)) + ' м³/ч; требуется ' + Math.round(meta.airReq) + ' м³/ч при Δt = ' + meta.dt + ' K)</td></tr>' +
        '<tr><th>Питание блока</th><td>' + r.m.volt + ' В (' + (r.m.volt === '220' ? '1~' : '3N~') + ', 50 Гц)</td></tr>' +
        (r.price != null ? '<tr><th>Ориентировочная стоимость</th><td>' + fmtRub(r.price) + ' за блок; Σ по схеме: ' + fmtRub(r.price * r.units) + '</td></tr>' : '') +
        '<tr><th>Оценка варианта</th><td>' + plainStatus(r) + '</td></tr>' +
        '</tbody></table>';
    });
    html += '<p class="pd-note">Примечания. Номинальные холодопроизводительности: серии Фотон и Бозон — при возвратном воздухе 24 °C / 50% RH; серия Струна — при 37 °C / 24% RH (снаружи 35 °C); серия Квант — явная 100% (наружные блоки −15…+45 °C). При отклонении условий фактическая производительность изменяется (derating-диаграммы предоставляются по запросу). Расход воздуха рассчитан по явному теплу: V ≈ Q×2982/Δt. Расчёт предварительный: конфигурацию, наружные блоки (FA-серия, R410A) и точные технические характеристики подтверждает поставщик. Для формирования коммерческого предложения заполните опросный лист на сайте.</p>';
    doc.innerHTML = html;
  }

  document.getElementById('selPdfBtn').addEventListener('click', function () {
    if (!lastSelRows || !lastSelRows.length) return;
    buildSelPdf();
    document.body.classList.add('print-doc');
    window.print();
  });

  window.addEventListener('afterprint', function () { document.body.classList.remove('print-doc'); });

  document.getElementById('selToSurvey').addEventListener('click', function () {
    if (!lastSel) return;
    var f5 = document.querySelectorAll('#sec-5 > .grid > .field');
    if (f5.length >= 6) {
      f5[0].querySelector('input').value = lastSel.load;
      f5[1].querySelector('input').value = lastSel.qs.toFixed(1);
      f5[3].querySelector('input').value = Math.round(lastSel.airReq);
      f5[4].querySelector('select').selectedIndex = { 'N': 0, 'N+1': 1, '2N': 3 }[lastSel.red];
      f5[5].querySelector('input').value = lastSel.units;
    }
    var f6 = document.querySelectorAll('#sec-6 > .grid > .field');
    if (f6.length >= 3) {
      f6[0].querySelector('select').selectedIndex = { 'P': 0, 'IR': 1, 'S': 2, 'L': 3 }[lastSel.series];
      f6[1].querySelector('input').value = lastSel.model.id;
      f6[2].querySelector('input').value = lastSel.units;
    }
    document.querySelectorAll('#sec-2 .checks label, #sec-6 .checks label').forEach(function (l) {
      var cb = l.querySelector('input[type=checkbox]');
      if (!cb) return;
      var t = l.innerText;
      if (t.indexOf('In-row') > -1) cb.checked = (lastSel.placement === 'row');
      if (t.indexOf('Ряды стоек') > -1) cb.checked = (lastSel.placement === 'row');
      if (t.indexOf('Свободная расстановка') > -1) cb.checked = (lastSel.placement !== 'row' && lastSel.placement !== 'rack');
      if (t.indexOf('В стойку') > -1) cb.checked = (lastSel.placement === 'rack');
    });
    if (lastSelMarks && lastSelMarks.length) {
      document.querySelectorAll('#sec-6 .checks label, #sec-9 .checks label').forEach(function (l) {
        var cb = l.querySelector('input[type=checkbox]');
        if (!cb) return;
        var t = l.innerText;
        lastSelMarks.forEach(function (mk) { if (t.indexOf(mk) > -1) cb.checked = true; });
      });
    }
    location.hash = '#survey';
    route();
  });

  /* ---------- Панель администратора ---------- */
  var ADMIN_KEY = 'impul_site_admin_v1';
  var ADMIN = {
    state: (function () {
      try { return JSON.parse(localStorage.getItem(ADMIN_KEY) || '{}') || {}; }
      catch (e) { return {}; }
    })(),
    save: function () {
      try { localStorage.setItem(ADMIN_KEY, JSON.stringify(this.state)); } catch (e) {}
    }
  };

  var lockableSel = '#page-survey .field input, #page-survey .field select, #page-survey .field textarea, #page-survey .checks input';
  var sessionLocked = false;

  function setLock(on) {
    document.querySelectorAll(lockableSel).forEach(function (el) {
      if (el.type === 'checkbox' || el.tagName === 'SELECT') { el.disabled = on; }
      else { el.readOnly = on; }
    });
    document.body.classList.toggle('locked', on);
    var lockBanner = document.getElementById('lockBanner');
    if (lockBanner) lockBanner.style.display = on ? '' : 'none';
  }

  function reqLinks(kind, val) {
    document.querySelectorAll('[data-req="' + kind + '"]').forEach(function (el) {
      el.textContent = val;
      if (kind === 'tel') el.href = 'tel:' + val.replace(/[^+\d]/g, '');
      if (kind === 'mail') el.href = 'mailto:' + val;
      if (kind === 'site') el.href = val.indexOf('http') === 0 ? val : 'https://' + val;
    });
  }

  function applyAdmin() {
    var s = ADMIN.state;
    if (s.brandTm) { document.getElementById('brandTm').textContent = s.brandTm; document.getElementById('footerTm').textContent = s.brandTm; }
    if (s.brandSub) document.getElementById('brandSub').textContent = s.brandSub;
    if (s.orgName) { document.getElementById('orgName').textContent = s.orgName; document.getElementById('footerOrg').textContent = s.orgName; document.getElementById('sigOrg').textContent = s.orgName + ' (ФИО, должность, подпись, дата)'; }
    if (s.reqAddr) reqLinks('addr', s.reqAddr);
    if (s.reqTel) reqLinks('tel', s.reqTel);
    if (s.reqMail) reqLinks('mail', s.reqMail);
    if (s.reqSite) reqLinks('site', s.reqSite);
    if (s.emailTo) document.getElementById('sendHint').textContent = s.emailTo;
    for (var i = 1; i <= 12; i++) {
      var sec = document.getElementById('sec-' + i);
      if (sec) sec.style.display = s['hide' + i] ? 'none' : '';
    }
    var sig = document.getElementById('sec-sig');
    if (sig) sig.style.display = s.hidesig ? 'none' : '';
    if ('locked' in s) { delete s.locked; ADMIN.save(); }
    setLock(sessionLocked || !!s.lockOnLoad);
  }

  function fillPanel() {
    var s = ADMIN.state;
    var set = function (id, v) { var el = document.getElementById(id); if (el) el.value = v || ''; };
    set('apEmail', s.emailTo); set('apSubject', s.subject); set('apB24', s.b24Webhook); set('apB24User', s.b24User);
    set('apBrand', s.brandTm); set('apSub', s.brandSub); set('apOrg', s.orgName);
    set('apAddr', s.reqAddr); set('apTel', s.reqTel); set('apMail', s.reqMail); set('apSite', s.reqSite);
    set('apPanelPass', '');
    for (var i = 1; i <= 12; i++) {
      var cb = document.getElementById('apHide' + i);
      if (cb) cb.checked = !!s['hide' + i];
    }
    var sigCb = document.getElementById('apHideSig');
    if (sigCb) sigCb.checked = !!s.hidesig;
    var lockOnLoadCb = document.getElementById('apLockOnLoad');
    if (lockOnLoadCb) lockOnLoadCb.checked = !!s.lockOnLoad;
  }

  /* ---------- Пароль доступа к панели ---------- */
  function fallbackHash(str) { var h = 5381; for (var i = 0; i < str.length; i++) { h = ((h << 5) + h + str.charCodeAt(i)) | 0; } return 'fb' + (h >>> 0).toString(16); }
  function hashStr(str) {
    if (window.crypto && window.crypto.subtle && window.crypto.subtle.digest && window.TextEncoder) {
      return window.crypto.subtle.digest('SHA-256', new TextEncoder().encode(str)).then(function (buf) {
        return Array.prototype.map.call(new Uint8Array(buf), function (b) { return ('0' + b.toString(16)).slice(-2); }).join('');
      }).catch(function () { return fallbackHash(str); });
    }
    return Promise.resolve(fallbackHash(str));
  }
  var DEFAULT_PANEL_PASS = '12345'; // пароль по умолчанию — смените его в панели!
  function ensurePanelPass() {
    var s = ADMIN.state;
    if (!s.panelPass) {
      var p = prompt('Панель защищена паролем по умолчанию "12345". Введите его для входа (смените в разделе «Блокировка данных»):');
      if (p === null) return Promise.resolve(false);
      return hashStr(DEFAULT_PANEL_PASS).then(function (hDefault) {
        return hashStr(p).then(function (h) {
          if (h === hDefault) {
            s.panelPass = hDefault; ADMIN.save();
            return true;
          }
          alert('Неверный пароль — панель не открыта.');
          return false;
        });
      });
    }
    var p = prompt('Панель защищена. Введите пароль доступа к панели:');
    if (p === null) return Promise.resolve(false);
    return hashStr(p).then(function (h) {
      if (h === s.panelPass) return true;
      alert('Неверный пароль — панель не открыта.');
      return false;
    });
  }

  var panel = document.getElementById('adminPanel');
  var btn = document.getElementById('adminBtn');

  function apStatus(msg) { document.getElementById('apStatus').textContent = msg; }

  btn.addEventListener('click', function () {
    ensurePanelPass().then(function (ok) {
      if (ok) { panel.classList.toggle('open'); fillPanel(); }
    });
  });
  document.getElementById('apClose').addEventListener('click', function () { panel.classList.remove('open'); document.getElementById('apPricesBlock').style.display = 'none'; document.getElementById('apOptBlock').style.display = 'none'; });

  function renderPriceInputs() {
    var s = ADMIN.state;
    var list = document.getElementById('apPriceList');
    list.innerHTML = MODELS.map(function (m) {
      var v = (s.prices && s.prices[m.id] != null) ? s.prices[m.id] : '';
      return '<label>' + m.id + ' (база ' + m.base + ')<input type="number" class="ap-price" data-model="' + m.id.replace(/"/g, '&quot;') + '" value="' + v + '"></label>';
    }).join('');
  }

  function normKey(s) {
    return String(s || '').toLowerCase().replace(/импульс/g, ' ').replace(/[()"„«»]/g, ' ').replace(/[^a-zа-яё0-9.\- ]/g, ' ').replace(/\s+/g, ' ').trim();
  }

  function parsePrice(v) {
    if (v == null) return NaN;
    var x = String(v).replace(/[\s\u00A0]/g, '').replace(',', '.').replace(/[^\d.]/g, '');
    return parseFloat(x);
  }

  function matchModel(name) {
    var k = normKey(name);
    if (!k) return null;
    for (var i = 0; i < MODELS.length; i++) if (normKey(MODELS[i].id) === k) return MODELS[i];
    for (i = 0; i < MODELS.length; i++) if (normKey(MODELS[i].base) === k) return MODELS[i];
    for (i = 0; i < MODELS.length; i++) { var b = normKey(MODELS[i].base); if (b && k.indexOf(b) > -1) return MODELS[i]; }
    for (i = 0; i < MODELS.length; i++) { var id = normKey(MODELS[i].id); if (id && k.indexOf(id) > -1) return MODELS[i]; }
    return null;
  }

  function applyPriceRows(rows) {
    var s = ADMIN.state;
    s.prices = s.prices || {};
    var ok = 0, unknown = [];
    rows.forEach(function (r) {
      var price = parsePrice(r.price);
      var m = matchModel(r.name);
      if (m && !isNaN(price) && price > 0) { s.prices[m.id] = price; ok++; }
      else if (!isNaN(price)) unknown.push(String(r.name || '?').trim());
    });
    ADMIN.save();
    renderPriceInputs();
    apStatus(ok + ' цен загружено' + (unknown.length ? '. Не распознаны строки: ' + unknown.slice(0, 5).join('; ') + (unknown.length > 5 ? '…' : '') + '. Ищите совпадение по названию модели или базе .' : '.'));
  }

  function parseCsv(text) {
    text = text.replace(/^\uFEFF/, '');
    var sep = (text.split('\n')[0].indexOf(';') > -1) ? ';' : ',';
    var out = [];
    text.split(/\r?\n/).forEach(function (line) {
      if (!line.trim()) return;
      var cells = [], cur = '', inQ = false;
      for (var i = 0; i < line.length; i++) {
        var ch = line[i];
        if (inQ) {
          if (ch === '"' && line[i + 1] === '"') { cur += '"'; i++; }
          else if (ch === '"') inQ = false;
          else cur += ch;
        } else if (ch === '"') inQ = true;
        else if (ch === sep) { cells.push(cur); cur = ''; }
        else cur += ch;
      }
      cells.push(cur);
      for (var j = cells.length - 1; j >= 1; j--) {
        if (parsePrice(cells[j]) > 0) { out.push({ name: cells[j - 1], price: cells[j] }); break; }
      }
    });
    return out;
  }

  function loadXlsxLib(cb) {
    if (window.XLSX) return cb();
    var sc = document.createElement('script');
    sc.src = 'https://cdn.jsdelivr.net/npm/xlsx@0.18.5/dist/xlsx.full.min.js';
    sc.onload = cb;
    sc.onerror = function () { apStatus('Не удалось загрузить парсер XLSX (нужен интернет). Сохраните таблицу как CSV — импорт CSV работает без сети.'); };
    document.head.appendChild(sc);
  }

  document.getElementById('apPriceImport').addEventListener('click', function () { document.getElementById('apPriceFile').click(); });

  document.getElementById('apPriceFile').addEventListener('change', function () {
    var f = this.files[0];
    this.value = '';
    if (!f) return;
    if (/\.csv$/i.test(f.name)) {
      var rd = new FileReader();
      rd.onload = function () {
        var rows = parseCsv(rd.result);
        if (!rows.length) { apStatus('В CSV не найдено строк с ценами (нужна колонка с числами).'); return; }
        applyPriceRows(rows);
      };
      rd.readAsText(f, 'utf-8');
    } else {
      loadXlsxLib(function () {
        var rd2 = new FileReader();
        rd2.onload = function () {
          try {
            var wb = XLSX.read(rd2.result, { type: 'array' });
            var arr = XLSX.utils.sheet_to_json(wb.Sheets[wb.SheetNames[0]], { header: 1 });
            var rows = [];
            arr.forEach(function (c) {
              if (!c || !c.length) return;
              for (var i = c.length - 1; i >= 1; i--) {
                var p = (typeof c[i] === 'number') ? c[i] : parsePrice(c[i]);
                if (p > 0) { rows.push({ name: c[i - 1], price: p }); break; }
              }
            });
            if (!rows.length) { apStatus('В файле не найдено строк вида «модель — цена».'); return; }
            applyPriceRows(rows);
          } catch (e) { apStatus('Ошибка чтения файла: ' + e.message); }
        };
        rd2.readAsArrayBuffer(f);
      });
    }
  });

  document.getElementById('apPriceTpl').addEventListener('click', function () {
    var head = '\uFEFFМодель;База;Цена, ₽\n';
    var body = MODELS.map(function (m) { return m.id + ';' + m.base + ';'; }).join('\n');
    var blob = new Blob([head + body + '\n'], { type: 'text/csv;charset=utf-8' });
    var a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = 'impuls_prices_template.csv';
    document.body.appendChild(a); a.click(); document.body.removeChild(a);
  });

  function renderOptInputs() {
    var s = ADMIN.state;
    var list = document.getElementById('apOptList');
    var mk = function (o) {
      var v = (s.optPrices && s.optPrices[o] != null) ? s.optPrices[o] : '';
      return '<label>' + o + '<input type="number" class="ap-opt" data-opt="' + o.replace(/"/g, '&quot;') + '" value="' + v + '"></label>';
    };
    list.innerHTML = '<div class="ap-title" style="font-size:12px;">Опции внутреннего блока</div>' + OPT_OPTS.map(mk).join('') +
      '<div class="ap-title" style="font-size:12px;">Протоколы и интеграция</div>' + OPT_PROTOS.map(mk).join('');
  }

  document.getElementById('apOptShow').addEventListener('click', function () {
    var s = ADMIN.state;
    var block = document.getElementById('apOptBlock');
    if (block.style.display === 'none') {
      if (s.pin) {
        var p = prompt('Введите PIN для доступа к ценам опций:');
        if (p === null) return;
        if (p !== s.pin) { apStatus('Неверный PIN — ввод цен опций недоступен.'); return; }
      }
      renderOptInputs();
      block.style.display = '';
      apStatus('Цены опций: пустое поле — опция без цены. Прибавляются к цене блока в корзине.');
    } else {
      block.style.display = 'none';
      apStatus('Блок цен опций скрыт.');
    }
  });

  document.getElementById('apPriceShow').addEventListener('click', function () {
    var s = ADMIN.state;
    var block = document.getElementById('apPricesBlock');
    if (block.style.display === 'none') {
      if (s.pin) {
        var p = prompt('Введите PIN для доступа к ценам:');
        if (p === null) return;
        if (p !== s.pin) { apStatus('Неверный PIN — ввод цен недоступен.'); return; }
      }
      renderPriceInputs();
      block.style.display = '';
      apStatus(s.pin ? 'Доступ к ценам открыт.' : 'PIN не установлен — цены видны без пароля. Задайте PIN в блоке «Блокировка данных» и сохраните настройки.');
    } else {
      block.style.display = 'none';
      apStatus('Блок цен скрыт.');
    }
  });

  document.getElementById('apSave').addEventListener('click', function () {
    var s = ADMIN.state;
    var val = function (id) { return (document.getElementById(id).value || '').trim(); };
    s.emailTo = val('apEmail'); s.subject = val('apSubject');
    s.brandTm = val('apBrand'); s.brandSub = val('apSub'); s.orgName = val('apOrg');
    s.reqAddr = val('apAddr'); s.reqTel = val('apTel'); s.reqMail = val('apMail'); s.reqSite = val('apSite');
    s.b24Webhook = val('apB24'); s.b24User = val('apB24User');
    s.prices = s.prices || {};
    var priceInputs = document.querySelectorAll('#apPriceList .ap-price');
    if (priceInputs.length) {
      s.prices = {};
      priceInputs.forEach(function (inp) {
        var v = parseFloat(inp.value);
        var key = inp.getAttribute('data-model');
        if (key) { if (!isNaN(v) && v > 0) s.prices[key] = v; }
      });
    }
    var optInputs = document.querySelectorAll('#apOptList .ap-opt');
    if (optInputs.length) {
      s.optPrices = {};
      optInputs.forEach(function (inp) {
        var v = parseFloat(inp.value);
        var key = inp.getAttribute('data-opt');
        if (key) { if (!isNaN(v) && v > 0) s.optPrices[key] = v; }
      });
    }
    var pin = val('apPin');
    if (pin) { s.pin = pin; }
    var newPanelPass = val('apPanelPass');
    for (var i = 1; i <= 12; i++) s['hide' + i] = document.getElementById('apHide' + i).checked;
    s.hidesig = document.getElementById('apHideSig').checked;
    var lockOnLoadCb = document.getElementById('apLockOnLoad');
    if (lockOnLoadCb) s.lockOnLoad = lockOnLoadCb.checked;
    if (newPanelPass) {
      hashStr(newPanelPass).then(function (h) {
        s.panelPass = h; ADMIN.save(); applyAdmin();
        apStatus('Настройки сохранены. Пароль панели обновлён.');
      });
    } else {
      ADMIN.save(); applyAdmin();
      apStatus('Настройки сохранены.');
    }
  });

  document.getElementById('apLock').addEventListener('click', function () {
    sessionLocked = true; applyAdmin();
    apStatus('Поля заблокированы для текущей сессии — после перезагрузки страницы будут разблокированы. Чтобы блокировать при каждом открытии, включите галочку в блоке «Блокировка данных» и сохраните настройки.');
  });

  document.getElementById('apUnlock').addEventListener('click', function () {
    var s = ADMIN.state;
    if (s.pin) {
      var p = prompt('Введите PIN разблокировки:');
      if (p === null) { return; }
      if (p !== s.pin) { apStatus('Неверный PIN — разблокировка запрещена.'); return; }
    }
    sessionLocked = false; applyAdmin();
    apStatus('Поля разблокированы.');
  });

  document.getElementById('apClear').addEventListener('click', function () {
    if (!confirm('Очистить все заполненные поля листа? Настройки панели сохранятся.')) return;
    document.querySelectorAll(lockableSel).forEach(function (el) {
      if (el.type === 'checkbox') { el.checked = false; el.disabled = false; }
      else if (el.tagName === 'SELECT') { el.selectedIndex = 0; el.disabled = false; }
      else { el.value = ''; el.readOnly = false; }
    });
    sessionLocked = false;
    document.body.classList.remove('locked');
    apStatus('Все поля очищены и разблокированы.');
  });

  document.getElementById('apReset').addEventListener('click', function () {
    if (!confirm('Сбросить настройки панели (реквизиты, адресат, видимость разделов, PIN, цены, пароль панели и блокировка)?')) return;
    try { localStorage.removeItem(ADMIN_KEY); } catch (e) {}
    ADMIN.state = {};
    document.getElementById('apPricesBlock').style.display = 'none';
    reqLinks('addr', DEFAULTS.reqAddr);
    reqLinks('tel', DEFAULTS.reqTel);
    reqLinks('mail', DEFAULTS.reqMail);
    reqLinks('site', DEFAULTS.reqSite);
    document.getElementById('brandTm').textContent = DEFAULTS.brandTm;
    document.getElementById('footerTm').textContent = DEFAULTS.brandTm;
    document.getElementById('brandSub').textContent = DEFAULTS.brandSub;
    document.getElementById('orgName').textContent = DEFAULTS.orgName;
    document.getElementById('footerOrg').textContent = DEFAULTS.orgName;
    document.getElementById('sigOrg').textContent = DEFAULTS.orgName + ' (ФИО, должность, подпись, дата)';
    document.getElementById('sendHint').textContent = EMAIL;
    fillPanel(); applyAdmin();
    apStatus('Настройки сброшены к значениям по умолчанию.');
  });

  /* ---------- Инженерия ---------- */
  var engSel = document.getElementById('engAirMode');
  if (engSel) {
    engSel.addEventListener('change', function () {
      var qMode = engSel.value === 'q';
      document.getElementById('engAirQ1').style.display = qMode ? '' : 'none';
      document.getElementById('engAirQ2').style.display = qMode ? '' : 'none';
      document.getElementById('engAirV1').style.display = qMode ? 'none' : '';
      document.getElementById('engAirV2').style.display = qMode ? 'none' : '';
    });

    document.getElementById('engAirGo').addEventListener('click', function () {
      var out = document.getElementById('engAirOut');
      var loss = parseFloat(document.getElementById('engAirLoss').value) || 0;
      var k = 1 + Math.max(0, loss) / 100;
      if (engSel.value === 'q') {
        var q = parseFloat(document.getElementById('engAirQ').value);
        var dt = parseFloat(document.getElementById('engAirDt').value);
        if (!(q > 0) || !(dt > 0)) { out.textContent = 'Укажите тепловыделение и Δt.'; return; }
        var l = q * 2982 / dt * k;
        out.textContent = 'Требуемый расход воздуха: ' + Math.round(l).toLocaleString('ru-RU') + ' м³/ч' + (loss > 0 ? ' (с запасом ' + loss + '%)' : '') + '. Для сравнения: серии Квант ~700–2300, Фотон ~2000–5500, Струна ~2850–11600, Бозон ~8550–32000 м³/ч.';
      } else {
        var v = parseFloat(document.getElementById('engAirV').value);
        var n = parseFloat(document.getElementById('engAirN').value);
        if (!(v > 0) || !(n > 0)) { out.textContent = 'Укажите объём помещения и кратность.'; return; }
        var l2 = v * n * k;
        out.textContent = 'Требуемый расход воздуха: ' + Math.round(l2).toLocaleString('ru-RU') + ' м³/ч (' + n + ' × ' + v + ' м³' + (loss > 0 ? ', с запасом ' + loss + '%' : '') + ').';
      }
    });

    function esSat(t) { return 6.112 * Math.exp(17.62 * t / (243.12 + t)); }
    function rhoSat(t) { return 216.7 * esSat(t) / (t + 273.15); }
    function pvFromRho(rho, tAir) { return rho * (273.15 + tAir) / 216.7; }
    function dewFromPv(pv) {
      if (!(pv > 0)) return NaN;
      var g = Math.log(pv / 6.112);
      return 243.12 * g / (17.62 - g);
    }

    document.getElementById('engHumRhGo').addEventListener('click', function () {
      var out = document.getElementById('engHumOut');
      var t = parseFloat(document.getElementById('engHumT').value);
      var rh = parseFloat(document.getElementById('engHumRh').value);
      if (isNaN(t) || !(rh >= 0 && rh <= 100)) { out.textContent = 'Укажите температуру и RH в диапазоне 0–100%.'; return; }
      var abs = rh / 100 * rhoSat(t);
      out.textContent = 'При ' + t + ' °C и ' + rh + ' % RH: абсолютная влажность ≈ ' + abs.toFixed(2) + ' г/м³; парциальное давление пара ≈ ' + (rh / 100 * esSat(t)).toFixed(2) + ' гПа; точка росы ≈ ' + dewFromPv(pvFromRho(abs, t)).toFixed(1) + ' °C.';
    });

    document.getElementById('engHumAbsGo').addEventListener('click', function () {
      var out = document.getElementById('engHumOut');
      var t = parseFloat(document.getElementById('engHumT').value);
      var a = parseFloat(document.getElementById('engHumAbs').value);
      if (isNaN(t) || !(a > 0)) { out.textContent = 'Укажите температуру и абсолютную влажность.'; return; }
      var rs = rhoSat(t);
      if (a > rs) { out.textContent = a + ' г/м³ при ' + t + ' °C превышает насыщение (' + rs.toFixed(2) + ' г/м³) — таких условий не существует, избыток пара сконденсируется.'; return; }
      out.textContent = 'При ' + t + ' °C и ' + a + ' г/м³: RH ≈ ' + (a / rs * 100).toFixed(1) + ' %; точка росы ≈ ' + dewFromPv(pvFromRho(a, t)).toFixed(1) + ' °C.';
    });

    document.getElementById('engDewGo').addEventListener('click', function () {
      var out = document.getElementById('engDewOut');
      var tDew = parseFloat(document.getElementById('engDewT').value);
      var a = parseFloat(document.getElementById('engDewAbs').value);
      if (a > 0) {
        if (isNaN(tDew)) { out.textContent = 'Для пересчёта абсолютной влажности укажите также температуру воздуха — она нужна для перевода г/м³ в парциальное давление.'; return; }
        var pvA = pvFromRho(a, tDew);
        var td = dewFromPv(pvA);
        out.textContent = 'Абсолютная влажность ' + a + ' г/м³ при ' + tDew + ' °C соответствует парциальному давлению ' + pvA.toFixed(2) + ' гПа; точка росы ≈ ' + td.toFixed(1) + ' °C. Конденсат выпадет на поверхностях холоднее ' + td.toFixed(1) + ' °C.';
        return;
      }
      var t = parseFloat(document.getElementById('engDewT').value);
      var rh = parseFloat(document.getElementById('engDewRh').value);
      if (isNaN(t) || !(rh >= 0 && rh <= 100)) { out.textContent = 'Укажите температуру и RH (0–100%) или абсолютную влажность.'; return; }
      var gamma = Math.log(Math.max(rh, 0.1) / 100) + (17.62 * t) / (243.12 + t);
      var td2 = 243.12 * gamma / (17.62 - gamma);
      out.textContent = 'При ' + t + ' °C / ' + rh + ' % RH точка росы ≈ ' + td2.toFixed(1) + ' °C. Поверхности холоднее этого значения будут покрываться конденсатом.';
    });
  }

    /* ---------- Фреоны: насыщение по калибровочным точкам ---------- */
    var REF = {
      'R410A': { pts: [[-50, 1.78], [-30, 3.98], [-10, 6.79], [0, 7.99], [10, 10.85], [20, 14.35], [30, 18.68], [40, 23.83], [50, 29.99], [60, 37.4]], glide: 0.1 },
      'R32': { pts: [[-50, 1.83], [-30, 4.15], [-10, 7.2], [0, 8.13], [10, 10.95], [20, 14.9], [30, 19.6], [40, 25.2], [50, 31.9], [60, 39.9]], glide: 0 },
      'R407C': { pts: [[-50, 1.18], [-30, 2.6], [-10, 4.85], [0, 6.3], [10, 8.4], [20, 11.3], [30, 14.7], [40, 18.9], [50, 23.8], [60, 29.6]], glide: 4.5 },
      'R404A': { pts: [[-40, 1.46], [-20, 3.16], [0, 5.7], [10, 7.6], [20, 10.0], [30, 12.9], [40, 16.4], [50, 20.6], [60, 25.7]], glide: 0.7 },
      'R507': { pts: [[-40, 1.55], [-20, 3.35], [0, 6.05], [10, 8.1], [20, 10.6], [30, 13.7], [40, 17.4], [50, 21.9], [60, 27.2]], glide: 0 },
      'R134a': { pts: [[-40, 0.51], [-20, 1.33], [0, 2.92], [10, 4.15], [20, 5.73], [30, 7.7], [40, 10.17], [50, 13.19], [60, 16.82], [70, 21.17]], glide: 0 },
      'R22': { pts: [[-40, 1.05], [-20, 2.45], [0, 4.98], [10, 6.81], [20, 9.13], [30, 11.94], [40, 15.33], [50, 19.42], [60, 24.27]], glide: 0 },
      'R290': { pts: [[-30, 2.0], [-10, 3.4], [0, 4.76], [10, 6.3], [20, 8.35], [30, 10.8], [40, 13.6], [50, 17.0]], glide: 0 }
    };

    function tSatFromP(ref, pAbs) {
      var pts = ref.pts;
      if (!(pAbs > 0) || pAbs <= pts[0][1] || pAbs >= pts[pts.length - 1][1]) return null;
      for (var i = 1; i < pts.length; i++) {
        if (pAbs <= pts[i][1]) {
          var l0 = Math.log(pts[i - 1][1]), l1 = Math.log(pts[i][1]);
          return pts[i - 1][0] + (pts[i][0] - pts[i - 1][0]) * (Math.log(pAbs) - l0) / (l1 - l0);
        }
      }
      return null;
    }

    function pSatFromT(ref, t) {
      var pts = ref.pts;
      if (t < pts[0][0] || t > pts[pts.length - 1][0]) return null;
      for (var i = 1; i < pts.length; i++) {
        if (t <= pts[i][0]) {
          var l0 = Math.log(pts[i - 1][1]), l1 = Math.log(pts[i][1]);
          return Math.exp(l0 + (l1 - l0) * (t - pts[i - 1][0]) / (pts[i][0] - pts[i - 1][0]));
        }
      }
      return null;
    }

    document.getElementById('engRefGo').addEventListener('click', function () {
      var out = document.getElementById('engRefOut');
      var ref = REF[document.getElementById('engRefSel').value];
      var p = parseFloat(document.getElementById('engRefP').value);
      var isAbs = document.getElementById('engRefPMode').value === 'a';
      var pAbs = isAbs ? p : p + 1.013;
      var tSat = tSatFromP(ref, pAbs);
      if (!tSat) { out.textContent = 'Давление вне диапазона калибровки фреона (' + ref.pts[0][1] + '…' + ref.pts[ref.pts.length - 1][1] + ' бар абс). Проверьте значение и тип давления.'; return; }
      var msg = document.getElementById('engRefSel').value + ': при ' + p + ' бар ' + (isAbs ? 'абс' : 'изб') + ' → t° насыщения ≈ ' + tSat.toFixed(1) + ' °C' + (ref.glide > 1 ? ' (средняя; глайд ≈ ' + ref.glide + ' K)' : '') + '.';
      var ts = parseFloat(document.getElementById('engRefTsup').value);
      var tb = parseFloat(document.getElementById('engRefTsub').value);
      if (!isNaN(ts)) {
        var sh = ts - tSat;
        var shMsg = sh < 3 ? ' — очень мал, риск залива компрессора' : sh <= 12 ? ' — в норме' : sh <= 20 ? ' — высоковат, проверьте заправку/ТРВ' : ' — высокий, вероятна нехватка фреона или недогруз';
        msg += ' Перегрев: ' + sh.toFixed(1) + ' K' + shMsg + '.';
      }
      if (!isNaN(tb)) {
        var sc = tSat - tb;
        var scMsg = sc < 3 ? ' — мало, вероятен недостаток фреона' : sc <= 10 ? ' — в норме' : sc <= 15 ? ' — повышенное' : ' — высокое, проверьте переохладитель/регулировку';
        msg += ' Переохлаждение: ' + sc.toFixed(1) + ' K' + scMsg + '.';
      }
      out.textContent = msg;
    });

    document.getElementById('engPtGo').addEventListener('click', function () {
      var box = document.getElementById('engPtOut');
      var name = document.getElementById('engPtSel').value;
      var ref = REF[name];
      var step = parseInt(document.getElementById('engPtStep').value, 10);
      var t0 = Math.ceil(ref.pts[0][0] / step) * step;
      var t1 = Math.floor(ref.pts[ref.pts.length - 1][0] / step) * step;
      var rows = '';
      for (var t = t0; t <= t1; t += step) {
        var pa = pSatFromT(ref, t);
        rows += '<tr><td>' + t + '</td><td>' + pa.toFixed(2) + '</td><td>' + (pa - 1.013).toFixed(2) + '</td><td>' + (pa / 10).toFixed(3) + '</td></tr>';
      }
      box.innerHTML = '<table><thead><tr><th>t°, °C</th><th>P абс, бар</th><th>P изб, бар</th><th>P абс, МПа</th></tr></thead><tbody>' + rows + '</tbody></table>' +
        '<p class="hint">' + name + (ref.glide > 1 ? ' — зеотропная смесь, показана средняя температура насыщения (глайд ≈ ' + ref.glide + ' K).' : '.') + ' Давление абс. = изб. + 1,013 бар. Таблица построена по справочным точкам с интерполяцией — для charged-операций сверяйте с таблицей производителя.</p>';
    });

    var engVelShape = document.getElementById('engVelShape');
    engVelShape.addEventListener('change', function () {
      var rect = engVelShape.value === 'r';
      document.getElementById('engVelD1').style.display = rect ? 'none' : '';
      document.getElementById('engVelW1').style.display = rect ? '' : 'none';
      document.getElementById('engVelH1').style.display = rect ? '' : 'none';
    });

    document.getElementById('engVelGo').addEventListener('click', function () {
      var out = document.getElementById('engVelOut');
      var q = parseFloat(document.getElementById('engVelQ').value);
      if (!(q > 0)) { out.textContent = 'Укажите расход воздуха.'; return; }
      if (engVelShape.value === 'c') {
        var d = parseFloat(document.getElementById('engVelD').value);
        if (!(d > 0)) { out.textContent = 'Укажите диаметр в мм.'; return; }
        var a = Math.PI * Math.pow(d / 1000, 2) / 4;
        var v = q / 3600 / a;
        out.textContent = 'Сечение Ø' + d + ' мм (A = ' + (a * 1e4).toFixed(0) + ' см²): скорость ≈ ' + v.toFixed(2) + ' м/с при ' + Math.round(q).toLocaleString('ru-RU') + ' м³/ч.';
      } else {
        var w = parseFloat(document.getElementById('engVelW').value);
        var h = parseFloat(document.getElementById('engVelH').value);
        if (!(w > 0) || !(h > 0)) { out.textContent = 'Укажите ширину и высоту в мм.'; return; }
        var ar = (w / 1000) * (h / 1000);
        var vr = q / 3600 / ar;
        var deq = 1.3 * Math.pow(w * h, 0.625) / Math.pow(w + h, 0.25);
        out.textContent = 'Сечение ' + w + '×' + h + ' мм (A = ' + (ar * 1e4).toFixed(0) + ' см²): скорость ≈ ' + vr.toFixed(2) + ' м/с при ' + Math.round(q).toLocaleString('ru-RU') + ' м³/ч. Эквивалентный диаметр ≈ ' + deq.toFixed(0) + ' мм.';
      }
    });

    var engPowMode = document.getElementById('engPowMode');
    engPowMode.addEventListener('change', function () {
      var toL = engPowMode.value === 'l';
      document.getElementById('engPowL1').style.display = toL ? 'none' : '';
      document.getElementById('engPowT1').style.display = '';
      document.getElementById('engPowQ1').style.display = toL ? '' : 'none';
    });

    document.getElementById('engPowGo').addEventListener('click', function () {
      var out = document.getElementById('engPowOut');
      var tAir = parseFloat(document.getElementById('engPowTemp').value);
      if (isNaN(tAir)) tAir = 24;
      var rho = 353 / (273.15 + tAir);
      var shr = parseFloat(document.getElementById('engPowShr').value);
      if (!(shr > 0.05 && shr <= 1)) shr = 1;
      var dt = parseFloat(document.getElementById('engPowT').value);
      if (engPowMode.value === 'q') {
        var l = parseFloat(document.getElementById('engPowL').value);
        if (!(l > 0) || !(dt > 0)) { out.textContent = 'Укажите расход и Δt.'; return; }
        var qq = rho * 1.006 * l * dt / 3600;
        out.textContent = 'Явная мощность ≈ ' + qq.toFixed(2) + ' кВт при ' + Math.round(l).toLocaleString('ru-RU') + ' м³/ч и Δt = ' + dt + ' K (ρ ≈ ' + rho.toFixed(3) + ' кг/м³ при ' + tAir + ' °C).' + (shr < 1 ? ' Полное тепло ≈ ' + (qq / shr).toFixed(2) + ' кВт при SHR = ' + shr + '.' : '');
      } else {
        var q2 = parseFloat(document.getElementById('engPowQ').value);
        if (!(q2 > 0) || !(dt > 0)) { out.textContent = 'Укажите мощность и Δt.'; return; }
        var l2 = q2 * 3600 / (rho * 1.006 * dt);
        out.textContent = 'Требуемый расход ≈ ' + Math.round(l2).toLocaleString('ru-RU') + ' м³/ч для отвода ' + q2 + ' кВт явного тепла при Δt = ' + dt + ' K (ρ ≈ ' + rho.toFixed(3) + ' кг/м³ при ' + tAir + ' °C).';
      }
    });

    /* ---------- 8. Бак-аккумулятор и расход теплоносителя ---------- */
    document.getElementById('engTankGo').addEventListener('click', function () {
      var out = document.getElementById('engTankOut');
      var q = parseFloat(document.getElementById('engTankQ').value);
      var t = parseFloat(document.getElementById('engTankT').value);
      var dt = parseFloat(document.getElementById('engTankDt').value);
      var c = parseFloat(document.getElementById('engTankFluid').value);
      if (!(q > 0) || !(t > 0) || !(dt > 0)) { out.textContent = 'Укажите мощность, время и Δt.'; return; }
      var v = q * t * 60 / (c * dt);
      out.textContent = 'Объём бака ≈ ' + v.toFixed(2) + ' м³ (' + Math.round(v * 1000).toLocaleString('ru-RU') + ' л) — накопить ' + q + ' кВт × ' + t + ' мин при Δt = ' + dt + ' K. Рекомендуется бак с запасом 10–20%.';
    });

    var engFlowMode = document.getElementById('engFlowMode');
    engFlowMode.addEventListener('change', function () {
      var air = engFlowMode.value === 'air';
      document.getElementById('engFlowQ1').style.display = air ? 'none' : '';
      document.getElementById('engFlowA1').style.display = air ? '' : 'none';
      document.getElementById('engFlowA2').style.display = air ? '' : 'none';
    });

    document.getElementById('engFlowGo').addEventListener('click', function () {
      var out = document.getElementById('engFlowOut');
      var q = parseFloat(document.getElementById('engFlowQ').value);
      var airSide = engFlowMode.value === 'air';
      if (airSide) {
        var la = parseFloat(document.getElementById('engFlowAir').value);
        var dta = parseFloat(document.getElementById('engFlowAirDt').value);
        if (!(la > 0) || !(dta > 0)) { out.textContent = 'Укажите расход воздуха и Δt воздуха.'; return; }
        var rhoAir = 353 / (273.15 + 24);
        q = rhoAir * 1.006 * la * dta / 3600;
      }
      var dtf = parseFloat(document.getElementById('engFlowDt').value);
      var c2 = parseFloat(document.getElementById('engFlowFluid').value);
      if (!(q > 0) || !(dtf > 0)) { out.textContent = 'Укажите мощность и Δt теплоносителя.'; return; }
      var g = q * 3600 / (c2 * dtf);
      out.textContent = 'Тепловая мощность: ' + q.toFixed(2) + ' кВт' + (airSide ? ' (по воздушной стороне)' : '') + '. Расход теплоносителя ≈ ' + g.toFixed(2) + ' м³/ч (' + Math.round(g * 1000).toLocaleString('ru-RU') + ' л/ч; ' + (g * 1000 / 60).toFixed(1) + ' л/мин) при Δt = ' + dtf + ' K.';
    });

    /* ---------- 9. Адиабатика ---------- */
    function adPs(t) { return 6.112 * Math.exp(17.62 * t / (243.12 + t)); }
    function adW(t, rh, PkPa) { var pv = rh / 100 * adPs(t); return 622 * pv / (PkPa * 10 - pv); }
    function adH(t, wG) { return 1.006 * t + (wG / 1000) * (2501 + 1.805 * t); }
    function adHSat(t, PkPa) { return adH(t, 622 * adPs(t) / (PkPa * 10 - adPs(t))); }

    var engAdMode = document.getElementById('engAdMode');
    engAdMode.addEventListener('change', function () {
      var byT = engAdMode.value === 't2';
      document.getElementById('engAdEff1').style.display = byT ? 'none' : '';
      document.getElementById('engAdT21').style.display = byT ? '' : 'none';
    });

    document.getElementById('engAdGo').addEventListener('click', function () {
      var out = document.getElementById('engAdOut');
      var L = parseFloat(document.getElementById('engAdQ').value);
      var t1 = parseFloat(document.getElementById('engAdT1').value);
      var rh1 = parseFloat(document.getElementById('engAdRh1').value);
      var P = parseFloat(document.getElementById('engAdP').value) || 101.3;
      if (!(L > 0) || isNaN(t1) || !(rh1 >= 0 && rh1 <= 100)) { out.textContent = 'Укажите расход, t° и RH входа.'; return; }
      var h1 = adH(t1, adW(t1, rh1, P));
      var lo = -40, hi = t1, twb;
      for (var i = 0; i < 60; i++) {
        var mid = (lo + hi) / 2;
        if (adHSat(mid, P) < h1) lo = mid; else hi = mid;
      }
      twb = (lo + hi) / 2;
      if (t1 - twb < 0.5) { out.textContent = 'Адиабатика неэффективна: воздух близок к насыщению (t° мокрого ≈ ' + twb.toFixed(1) + ' °C) — охладить нечем.'; return; }
      var t2, eff;
      if (engAdMode.value === 't2') {
        t2 = parseFloat(document.getElementById('engAdT2').value);
        if (isNaN(t2)) { out.textContent = 'Укажите выходную температуру.'; return; }
        if (t2 < twb - 0.1) { out.textContent = 't° выхода ниже температуры мокрого термометра (' + twb.toFixed(1) + ' °C) — физически недостижимо для адиабатного увлажнения. Проверьте измерения.'; return; }
        eff = (t1 - t2) / (t1 - twb) * 100;
      } else {
        eff = parseFloat(document.getElementById('engAdEff').value);
        if (!(eff > 0 && eff <= 100)) { out.textContent = 'Укажите эффективность 0–100%.'; return; }
        t2 = t1 - eff / 100 * (t1 - twb);
      }
      var w1 = adW(t1, rh1, P);
      var w2 = (h1 - 1.006 * t2) / (2501 + 1.805 * t2) * 1000;
      var rho = 353 / (273.15 + t1);
      var water = rho * L * (w2 - w1) / 1000;
      var pv2 = w2 * P * 10 / (622 + w2);
      var rh2 = Math.min(pv2 / adPs(t2) * 100, 100);
      var qSens = rho * 1.006 * L * (t1 - t2) / 3600;
      out.textContent = 't° мокрого входа ≈ ' + twb.toFixed(1) + ' °C. Выход: t2 ≈ ' + t2.toFixed(1) + ' °C (охлаждение ' + (t1 - t2).toFixed(1) + ' K), RH2 ≈ ' + rh2.toFixed(0) + ' %, эффективность ≈ ' + eff.toFixed(0) + ' %. Вода на испарение ≈ ' + water.toFixed(1) + ' л/ч (' + (water / 60).toFixed(2) + ' л/мин). Явное охлаждение ≈ ' + qSens.toFixed(1) + ' кВт.';
    });

  /* ---------- Корзина ---------- */
  var CART_KEY = 'impul_site_cart_v1';
  var cart = (function () {
    try { return JSON.parse(localStorage.getItem(CART_KEY) || '[]') || []; } catch (e) { return []; }
  })();
  function cartSave() {
    try { localStorage.setItem(CART_KEY, JSON.stringify(cart)); } catch (e) {}
    var c = document.getElementById('cartCount');
    if (c) c.textContent = String(cart.reduce(function (a, it) { return a + it.units; }, 0));
  }

  var OPT_OPTS = ['Электрический нагреватель', 'Пароувлажнитель', 'Дренажный насос', 'Дренаж самотёком', 'Фильтры повышенного класса', 'Выносные датчики t°/RH', 'Датчик протечки', 'Воздушный клапан', 'Цвет корпуса по RAL'];
  var OPT_PROTOS = ['CAN (серия Струна)', 'RS485 / Modbus RTU', 'Modbus TCP', 'SNMP (v2c / v3)', 'BACnet (IP / MS-TP)', 'Сухие контакты', 'Собственное ПО мониторинга «Импульс» / производителя'];
  var OPT_AIRFLOW = ['', 'Верхняя (upflow)', 'Верхняя фронтальная', 'Нижняя (downflow, в фальшпол)', 'В стойку 19″', 'In-row', 'Утопленный вентилятор (подпол ≥ 400 мм)'];

  function priceOf(id) { var p = ADMIN.state.prices; return (p && p[id] != null) ? p[id] : null; }

  function optPriceSum(it) {
    var op = ADMIN.state.optPrices || {};
    var s = 0;
    (it.opts || []).concat(it.protos || []).forEach(function (k) { if (op[k] != null) s += op[k]; });
    return s;
  }

  function optText(it) {
    var parts = [];
    if (it.airFlow) parts.push('раздача: ' + it.airFlow);
    if (it.opts && it.opts.length) parts.push('опции: ' + it.opts.join(', '));
    if (it.protos && it.protos.length) parts.push('протоколы: ' + it.protos.join(', '));
    if (it.note) parts.push('примечание: ' + it.note);
    return parts.join(' • ') || 'опции не выбраны';
  }

  var optOverlay = document.createElement('div');
  optOverlay.className = 'cart-overlay';
  optOverlay.id = 'optOverlay';
  document.body.appendChild(optOverlay);
  optOverlay.addEventListener('click', function (e) { if (e.target === optOverlay) optOverlay.classList.remove('open'); });

  var cartOverlay = document.createElement('div');
  cartOverlay.className = 'cart-overlay';
  cartOverlay.id = 'cartOverlay';
  document.body.appendChild(cartOverlay);
  cartOverlay.addEventListener('click', function (e) { if (e.target === cartOverlay) cartOverlay.classList.remove('open'); });

  function readFilterPrefill() {
    var opts = [], protos = [];
    document.querySelectorAll('#selOpts label input:checked').forEach(function (cb) { opts.push(cb.parentElement.innerText.trim()); });
    var map = { 'CAN (группа до 64 блоков)': 'CAN (серия Струна)', 'Modbus RTU (RS485)': 'RS485 / Modbus RTU', 'Modbus TCP': 'Modbus TCP', 'SNMP': 'SNMP (v2c / v3)', 'BACnet': 'BACnet (IP / MS-TP)' };
    document.querySelectorAll('#selProto label input:checked').forEach(function (cb) {
      var t = cb.parentElement.innerText.trim();
      if (map[t]) protos.push(map[t]);
    });
    var airMap = { up: 'Верхняя (upflow)', down: 'Нижняя (downflow, в фальшпол)', inrow: 'In-row', rack: 'В стойку 19″' };
    var av = document.getElementById('selAirflow').value;
    return { opts: opts, protos: protos, air: airMap[av] || '' };
  }

  function openOptions(m, preQty, pre) {
    pre = pre || { opts: [], protos: [], air: '' };
    optOverlay.innerHTML = '<div class="cart-modal">' +
      '<h3>Конфигурация: ' + escPdf(m.id) + ' <span style="font-weight:400;color:#637e96;">(база ' + escPdf(m.base) + ')</span></h3>' +
      '<div class="grid grid-3">' +
      '<div class="field"><label>Количество блоков, шт</label><input type="number" id="optQty" min="1" step="1" value="' + (preQty || 1) + '"></div>' +
      '<div class="field"><label>Раздача воздуха</label><select id="optAir">' + OPT_AIRFLOW.map(function (o) { return '<option value="' + o + '">' + (o || 'Не указана') + '</option>'; }).join('') + '</select></div>' +
      '<div class="field"><label>Примечание</label><input type="text" id="optNote" placeholder="например, цвет RAL 7016"></div>' +
      '</div>' +
      '<div class="sub">Опции внутреннего блока</div>' +
      '<div class="opt-grid">' + OPT_OPTS.map(function (o) { return '<label><input type="checkbox" class="opt-opt" value="' + escPdf(o) + '"> ' + escPdf(o) + '</label>'; }).join('') + '</div>' +
      '<div class="sub">Протоколы и интеграция</div>' +
      '<div class="opt-grid">' + OPT_PROTOS.map(function (o) { return '<label><input type="checkbox" class="opt-proto" value="' + escPdf(o) + '"> ' + escPdf(o) + '</label>'; }).join('') + '</div>' +
      '<div class="cart-btns"><button class="prim" id="optAdd" type="button">Добавить в корзину</button><button id="optCancel" type="button">Отмена</button></div>' +
      '</div>';
    optOverlay.classList.add('open');
    if (pre.air) document.getElementById('optAir').value = pre.air;
    optOverlay.querySelectorAll('.opt-opt').forEach(function (cb) { if (pre.opts.indexOf(cb.value) > -1) cb.checked = true; });
    optOverlay.querySelectorAll('.opt-proto').forEach(function (cb) { if (pre.protos.indexOf(cb.value) > -1) cb.checked = true; });
    document.getElementById('optCancel').addEventListener('click', function () { optOverlay.classList.remove('open'); });
    document.getElementById('optAdd').addEventListener('click', function () {
      var qty = Math.max(1, parseInt(document.getElementById('optQty').value, 10) || 1);
      var opts = [], protos = [];
      optOverlay.querySelectorAll('.opt-opt:checked').forEach(function (cb) { opts.push(cb.value); });
      optOverlay.querySelectorAll('.opt-proto:checked').forEach(function (cb) { protos.push(cb.value); });
      addToCart({ id: m.id, base: m.base, series: m.series, kw: m.kw, volt: m.volt, units: qty, airFlow: document.getElementById('optAir').value, opts: opts, protos: protos, note: fmt(document.getElementById('optNote').value) });
      optOverlay.classList.remove('open');
      renderCart();
    });
  }

  function itemSig(it) { return it.id + '|' + (it.airFlow || '') + '|' + (it.opts || []).join(',') + '|' + (it.protos || []).join(',') + '|' + (it.note || ''); }
  function addToCart(it) {
    var s = itemSig(it), found = null;
    cart.forEach(function (x) { if (!found && itemSig(x) === s) found = x; });
    if (found) found.units += it.units; else cart.push(it);
    cartSave();
  }

  function renderCart() {
    var total = 0, hasPrice = false;
    var html = '<div class="cart-modal"><h3>🛒 Корзина подбора</h3>';
    if (!cart.length) {
      html += '<p class="hint">Корзина пуста. Добавьте оборудование на страницах «Продукция» или «Подбор» — кнопка «＋ в корзину» у каждой модели.</p>';
    } else {
      html += cart.map(function (it, idx) {
        var p = priceOf(it.id);
        var op = optPriceSum(it);
        var unit = (p != null ? p : 0) + op;
        var show = (p != null || op > 0);
        if (show) { hasPrice = true; total += unit * it.units; }
        var priceStr = show ? 'за шт: ' + (p != null ? fmtRub(p) : 'блок — не задана') + (op > 0 ? ' + опции ' + fmtRub(op) : '') + ' = ' + fmtRub(unit) : 'цена не задана';
        return '<div class="cart-item"><div class="ci-head"><b>' + escPdf(it.id) + '</b><button class="ci-del" data-del="' + idx + '" type="button" title="Удалить">✕</button></div>' +
          '<div class="ci-opts">база ' + escPdf(it.base) + ' • ' + it.kw.toFixed(1) + ' кВт • питание ' + it.volt + ' В</div>' +
          '<div class="ci-opts">' + escPdf(optText(it)) + '</div>' +
          '<div class="ci-head" style="margin-top:6px;"><span>Кол-во: <input type="number" class="ci-qty" data-qty="' + idx + '" min="1" step="1" value="' + it.units + '"> шт × ' + priceStr + ' = <b>' + (show ? fmtRub(unit * it.units) : '—') + '</b></span></div></div>';
      }).join('');
      html += '<div class="cart-total">Σ по корзине: ' + (hasPrice ? fmtRub(total) : 'цены не заданы (задайте их в ⚙ Панель → 💰 Цены)') + '</div>';
    }
    html += '<p class="hint" id="cartStatus"></p>';
    html += '<div class="cart-btns">' +
      '<button class="prim" id="cartToSurvey" type="button">➡ Перенести в опросный лист</button>' +
      '<button id="cartExport" type="button">📄 Экспорт TXT</button>' +
      '<button id="cartCopy" type="button">📋 Скопировать</button>' +
      '<button id="cartClear" type="button">Очистить</button>' +
      '<button id="cartClose" type="button">Закрыть</button>' +
      '</div></div>';
    cartOverlay.innerHTML = html;
    cartOverlay.classList.add('open');
    cartOverlay.querySelectorAll('[data-del]').forEach(function (b) {
      b.addEventListener('click', function () { cart.splice(parseInt(b.getAttribute('data-del'), 10), 1); cartSave(); renderCart(); });
    });
    cartOverlay.querySelectorAll('[data-qty]').forEach(function (inp) {
      inp.addEventListener('change', function () {
        var i = parseInt(inp.getAttribute('data-qty'), 10);
        cart[i].units = Math.max(1, parseInt(inp.value, 10) || 1); cartSave(); renderCart();
      });
    });
    document.getElementById('cartClose').addEventListener('click', function () { cartOverlay.classList.remove('open'); });
    document.getElementById('cartClear').addEventListener('click', function () { if (confirm('Очистить корзину?')) { cart = []; cartSave(); renderCart(); } });
    document.getElementById('cartExport').addEventListener('click', function () { if (cart.length) downloadText('Корзина Импульс.txt', cartText()); });
    document.getElementById('cartCopy').addEventListener('click', function () {
      if (!cart.length) return;
      var st = document.getElementById('cartStatus');
      function ok() { st.textContent = 'Текст скопирован — вставьте его в письмо (Ctrl+V).'; }
      function fail() { st.textContent = 'Не удалось скопировать автоматически — воспользуйтесь экспортом TXT.'; }
      function fallback() {
        var ta = document.createElement('textarea'); ta.value = cartText(); document.body.appendChild(ta); ta.select();
        try { document.execCommand('copy'); ok(); } catch (e) { fail(); }
        document.body.removeChild(ta);
      }
      if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(cartText()).then(ok, fallback); else fallback();
    });
    document.getElementById('cartToSurvey').addEventListener('click', cartToSurvey);
  }

  function cartText() {
    var s = ADMIN.state;
    var org = s.orgName || 'ООО «Системотехника»';
    var lines = [org + ' • ТМ «Импульс» — корзина подбора оборудования', 'Дата: ' + new Date().toLocaleDateString('ru-RU'), ''];
    var total = 0, anyPrice = false;
    cart.forEach(function (it, i) {
      var p = priceOf(it.id);
      lines.push((i + 1) + '. ' + it.id + ' (база ' + it.base + ') × ' + it.units + ' шт — ' + it.kw.toFixed(1) + ' кВт, питание ' + it.volt + ' В');
      var ot = optText(it);
      if (ot !== 'опции не выбраны') lines.push('   ' + ot);
      var op = optPriceSum(it);
      if (p != null || op > 0) {
        anyPrice = true;
        var unit = (p != null ? p : 0) + op;
        total += unit * it.units;
        lines.push('   Цена за шт: ' + (p != null ? fmtRub(p) : 'блок — не задана') + (op > 0 ? ' + опции ' + fmtRub(op) : '') + ' = ' + fmtRub(unit) + ' × ' + it.units + ' = ' + fmtRub(unit * it.units));
      }
    });
    lines.push('');
    lines.push(anyPrice ? 'ИТОГО (без монтажа, ориентировочно): ' + fmtRub(total) : 'Цены не заданы — уточняйте у поставщика.');
    lines.push('Отправка запроса: lva@sstmk.ru • +7 (495) 255-03-39');
    return lines.join('\n');
  }

  function cartToSurvey() {
    if (!cart.length) return;
    var f6 = document.querySelectorAll('#sec-6 > .grid > .field');
    if (f6.length >= 3) {
      f6[1].querySelector('input').value = cart.map(function (it) { return it.id + ' ×' + it.units; }).join('; ');
      if (cart.length === 1) f6[2].querySelector('input').value = cart[0].units;
      var seriesSet = {};
      cart.forEach(function (it) { seriesSet[it.series] = true; });
      var keys = Object.keys(seriesSet);
      if (keys.length === 1) f6[0].querySelector('select').selectedIndex = { P: 0, IR: 1, S: 2, L: 3 }[keys[0]];
    }
    var marks = [];
    cart.forEach(function (it) {
      (it.opts || []).forEach(function (o) { if (marks.indexOf(o) < 0) marks.push(o); });
      (it.protos || []).forEach(function (o) { if (marks.indexOf(o) < 0) marks.push(o); });
      if (it.airFlow) { var a = it.airFlow.split(' (')[0]; if (marks.indexOf(a) < 0) marks.push(a); }
    });
    document.querySelectorAll('#sec-6 .checks label, #sec-9 .checks label').forEach(function (l) {
      var cb = l.querySelector('input[type=checkbox]');
      if (!cb) return;
      var t = l.innerText;
      marks.forEach(function (mk) { if (t.indexOf(mk) > -1) cb.checked = true; });
    });
    var ta = document.querySelector('#sec-12 textarea');
    if (ta) ta.value = (ta.value ? ta.value.replace(/\s*$/, '') + '\n\n' : '') + '--- Состав корзины ---\n' + cartText();
    cartOverlay.classList.remove('open');
    location.hash = '#survey'; route();
  }

  document.getElementById('cartBtn').addEventListener('click', renderCart);

  (function injectProducts() {
    document.querySelectorAll('#page-products .series-block table').forEach(function (tb) {
      var first = tb.querySelector('tr th');
      if (!first || first.textContent.trim() !== 'Модель') return;
      tb.querySelectorAll('tr').forEach(function (tr) {
        if (tr.querySelector('th')) {
          var th = document.createElement('th'); th.textContent = 'Корзина'; tr.appendChild(th); return;
        }
        var cells = tr.querySelectorAll('td');
        var name = cells[0] ? (cells[0].childNodes[0] ? cells[0].childNodes[0].textContent.trim() : cells[0].textContent.trim()) : '';
        var m = null;
        MODELS.forEach(function (mm) { if (!m && mm.id === name) m = mm; });
        if (!m) return;
        var td = tr.insertCell(-1);
        var b = document.createElement('button');
        b.className = 'add-cart-btn'; b.type = 'button'; b.textContent = '＋ в корзину';
        b.addEventListener('click', function () { openOptions(m, 1, { opts: [], protos: [], air: '' }); });
        td.appendChild(b);
      });
    });
  })();

  document.getElementById('selRows').addEventListener('click', function (e) {
    var b = e.target.closest('.add-cart-btn');
    if (!b) return;
    var idx = parseInt(b.getAttribute('data-cart-idx'), 10);
    var r = lastSelRows && lastSelRows[idx];
    if (r) openOptions(r.m, r.units, readFilterPrefill());
  });

  cartSave();

  route();
  applyAdmin();
})();
