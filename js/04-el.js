
/* ============ Инженерный пакет ОВИК (сборка 2.2): калькуляторы 16–25 ============ */
(function () {
  'use strict';
  function el(id) { return document.getElementById(id); }
  function num(id, def) { var v = parseFloat(String(el(id).value).replace(',', '.')); return isFinite(v) ? v : def; }
  function f(v, d) { if (!isFinite(v)) return '—'; return v.toLocaleString('ru-RU', { minimumFractionDigits: d, maximumFractionDigits: d }); }
  function pws(t) { return 611.2 * Math.exp(17.62 * t / (243.12 + t)); }

  /* 16. Психрометрия */
  function psyRun() {
    var T = num('engPsyT', 24), rh = num('engPsyRh', 50), P = num('engPsyP', 101.3) * 1000;
    if (!(T > -60 && T < 80) || rh <= 0 || rh > 100 || P < 50000) { el('engPsyOut').textContent = 'Проверьте входные данные: T от −60 до +80 °C, RH 1–100 %, давление 50–110 кПа.'; return; }
    var pv = rh / 100 * pws(T);
    var w = 0.62198 * pv / (P - pv);
    var h = 1.006 * T + w * (2501 + 1.86 * T);
    var rho = (P / (287.055 * (T + 273.15))) / (1 + 1.6078 * w);
    var lnpv = Math.log(pv / 611.2);
    var td = 243.12 * lnpv / (17.62 - lnpv);
    var lo = -50, hi = T, tw = T;
    for (var i = 0; i < 80; i++) {
      var mid = (lo + hi) / 2;
      var g = pws(mid) - 0.000662 * P * (T - mid) - pv;
      if (g < 0) lo = mid; else hi = mid;
      tw = mid;
    }
    el('engPsyOut').textContent = 'Влажный термометр: ' + f(tw, 1) + ' °C · Точка росы: ' + f(td, 1) + ' °C · Влагосодержание: ' + f(w * 1000, 1) + ' г/кг с.в. · Энтальпия: ' + f(h, 1) + ' кДж/кг с.в. · Плотность: ' + f(rho, 3) + ' кг/м³ · Парциальное давление пара: ' + f(pv / 1000, 2) + ' кПа';
  }

  /* 17. Фреоновая трасса R410A */
  function pickStd(d) {
    var std = [9.5, 12.7, 15.9, 19.1, 22.2, 28.6, 34.9, 41.2, 53.9, 66.7, 79.4, 92.5];
    for (var i = 0; i < std.length; i++) if (std[i] >= d) return std[i];
    return std[std.length - 1];
  }
  function traceRun() {
    var Q = num('engTraceQ', 40), Ll = num('engTraceLl', 20), Lg = num('engTraceLg', 25), H = num('engTraceH', 10);
    var kl = num('engTraceKl', 0.03), kg = num('engTraceKg', 0.25);
    if (!(Q > 0) || Ll < 0 || Lg < 0) { el('engTraceOut').textContent = 'Проверьте мощность и длины (неотрицательные).'; return; }
    var m = Q / 150; /* кг/с */
    var dLmin = Math.sqrt(4 * m / (Math.PI * 1050 * 2.0)) * 1000, dLmax = Math.sqrt(4 * m / (Math.PI * 1050 * 0.8)) * 1000;
    var dSmin = Math.sqrt(4 * m / (Math.PI * 26 * 15)) * 1000, dSmax = Math.sqrt(4 * m / (Math.PI * 26 * 8)) * 1000;
    var dDmin = Math.sqrt(4 * m / (Math.PI * 80 * 18)) * 1000, dDmax = Math.sqrt(4 * m / (Math.PI * 80 * 10)) * 1000;
    var loss = kl * Ll + kg * Lg + 0.3 * Math.abs(H);
    var loops = H > 3 ? Math.ceil(H / 6) : 0;
    el('engTraceOut').textContent = 'Жидкость: Ø' + f(dLmin, 1) + '–' + f(dLmax, 1) + ' мм (ближайший стандарт Ø' + pickStd(dLmax) + ') · Всасывание: Ø' + f(dSmin, 1) + '–' + f(dSmax, 1) + ' мм (ст. Ø' + pickStd(dSmax) + ') · Нагнетание: Ø' + f(dDmin, 1) + '–' + f(dDmax, 1) + ' мм (ст. Ø' + pickStd(dDmax) + '). Потеря производительности ≈ ' + f(loss, 1) + ' %' + (H > 0 && loops ? ' · масляные петли: ' + loops + ' шт. (каждые ~6 м подъёма)' : '') + '. Значения справочные — сверяйте с таблицами производителя модели.';
  }

  /* 18. Трубопровод воды/гликоля */
  function pipeRun() {
    var Q = num('engPipeQ', 100), dt = num('engPipeDt', 5), L = num('engPipeL', 50);
    var n90 = num('engPipeN90', 8), nT = num('engPipeNT', 2), kv = num('engPipeKv', 5);
    var fl = String(el('engPipeFl').value).split(',');
    var rho = parseFloat(fl[0]), cp = parseFloat(fl[1]), mu = parseFloat(fl[2]);
    if (!(Q > 0) || !(dt > 0) || L <= 0) { el('engPipeOut').textContent = 'Проверьте мощность, перепад и длину (положительные).'; return; }
    var m = Q / (cp / 1000 * dt); /* кг/с */
    var G = m * 3600 / rho; /* м³/ч */
    var DNs = [[25, 27.1], [32, 35.9], [40, 42.5], [50, 53.5], [65, 69.5], [80, 82.5], [100, 107.1], [125, 130.0], [150, 159.0]];
    var dn = null, d = null, v = 0;
    for (var i = 0; i < DNs.length; i++) {
      d = DNs[i][1] / 1000;
      v = G / 3600 / (Math.PI * d * d / 4);
      if (v <= 2.5) { dn = DNs[i][0]; break; }
    }
    if (dn === null) { dn = 'более DN150'; d = 0.159; v = G / 3600 / (Math.PI * d * d / 4); }
    var re = rho * v * d / mu;
    var lam = re > 2300 ? 0.316 / Math.pow(re, 0.25) : 64 / Math.max(re, 1);
    var zeta = n90 * 0.9 + nT * 1.8 + kv;
    var dpLine = lam * (L / d) * rho * v * v / 2 / 1000; /* кПа */
    var dpArm = zeta * rho * v * v / 2 / 1000;
    var pperm = dpLine * 1000 / L;
    el('engPipeOut').textContent = 'Расход: ' + f(G, 1) + ' м³/ч (' + f(m, 2) + ' кг/с) · Выбранный проход: ' + (typeof dn === 'number' ? 'DN' + dn : dn) + ' · скорость ' + f(v, 2) + ' м/с · Потери трения: ' + f(dpLine, 1) + ' кПа (' + f(pperm, 0) + ' Па/м) · Арматура: ' + f(dpArm, 1) + ' кПа · Итого Δp сети: ' + f(dpLine + dpArm, 1) + ' кПа';
  }

  /* 19. Насос */
  function pumpRun() {
    var G = num('engPumpG', 17.2), dp = num('engPumpDp', 80), hs = num('engPumpH', 5), eta = num('engPumpEta', 0.65);
    if (!(G > 0) || dp < 0 || hs < 0 || !(eta > 0.05 && eta <= 0.95)) { el('engPumpOut').textContent = 'Проверьте расход, потери и КПД (0,2–0,9).'; return; }
    var H = dp * 1000 / (998 * 9.81) + (el('engPumpLoop') && el('engPumpLoop').value === 'open' ? hs : 0);
    var Qm = G / 3600;
    var ph = 998 * 9.81 * Qm * H / 1000;
    var pe = ph / eta;
    el('engPumpOut').textContent = 'Напор насоса: ' + f(H, 1) + ' м · Гидравлическая мощность: ' + f(ph, 2) + ' кВт · Электрическая (при КПД ' + f(eta * 100, 0) + ' %): ' + f(pe, 2) + ' кВт · Годовая энергия (8760 ч): ' + f(pe * 8760, 0) + ' кВт·ч. Подбирайте по каталогу с запасом 10–15 %.';
  }

  /* 20. Расширительный бак */
  function expRun() {
    var V = num('engExpV', 500), dt = num('engExpDt', 20), p0 = num('engExpP0', 1.5), pv = num('engExpPv', 4);
    var eps = parseFloat(String(el('engExpFl').value));
    if (!(V > 0) || !(dt > 0) || !(p0 > 0) || !(pv > p0)) { el('engExpOut').textContent = 'Проверьте объём, перепад и давления: настройка клапана должна быть выше давления наполнения.'; return; }
    var dV = V * eps * dt;
    var Vb = dV * pv / (pv - p0) * 1.1;
    el('engExpOut').textContent = 'Расширение теплоносителя: ' + f(dV, 1) + ' л · Расчётный объём бака (с запасом 10 %): ' + f(Vb, 1) + ' л. Проверьте минимальное давление на всасе насоса (NPSH) и завоздушивание; при объёме системы более 10 м³ рассмотрите открыто-дыхательный бак или мембранные группы большего номинала.';
  }

  /* 21. Kvs */
  function kvsRunQ() {
    var Q = num('engKvsQ', 17.2), dp = num('engKvsDp', 0.3);
    if (!(Q > 0) || !(dp > 0)) { el('engKvsOut').textContent = 'Проверьте расход и перепад (положительные).'; return; }
    var kv = Q / Math.sqrt(dp);
    el('engKvsOut').textContent = 'Требуемый Kvs: ' + f(kv, 1) + ' → ближайший из ряда: ' + pickKvs(kv) + '. При обратном расчёте: Δp на этом клапане при данном расходе — кнопка «Kvs → перепад».';
  }
  function kvsRunK() {
    var kv = num('engKvsK', 25), Q = num('engKvsQ', 17.2);
    if (!(kv > 0) || !(Q > 0)) { el('engKvsOut').textContent = 'Проверьте Kvs и расход (положительные).'; return; }
    var dp = Math.pow(Q / kv, 2);
    el('engKvsOut').textContent = 'Перепад на клапане Kvs ' + f(kv, 1) + ' при расходе ' + f(Q, 1) + ' м³/ч: ' + f(dp, 3) + ' бар (' + f(dp * 100, 0) + ' кПа). Авторитет клапана = Δp клапана / Δp контура; цель — 0,3–0,5.';
  }
  function pickKvs(kv) {
    var row = [1.0, 1.6, 2.5, 4, 6.3, 10, 16, 25, 40, 63, 100, 160, 250];
    for (var i = 0; i < row.length; i++) if (row[i] >= kv) return row[i];
    return row[row.length - 1];
  }

  /* 22. Фрикулинг */
  var REGIONS = {
    "Москва": [4637, 637, 740, 927],
    "Санкт-Петербург": [4789, 590, 898, 881],
    "Екатеринбург": [5037, 618, 739, 862],
    "Новосибирск": [5117, 571, 685, 785],
    "Нижний Новгород": [4795, 549, 709, 903],
    "Казань": [4780, 499, 627, 812],
    "Самара": [4473, 551, 563, 730],
    "Ростов-на-Дону": [3670, 614, 713, 501],
    "Краснодар": [3249, 466, 922, 589],
    "Красноярск": [5316, 633, 687, 754],
    "Иркутск": [5296, 637, 712, 798],
    "Хабаровск": [4771, 492, 583, 738],
    "Владивосток": [4467, 803, 842, 888],
    "Тюмень": [5103, 626, 732, 842],
    "Омск": [4989, 564, 674, 800],
    "Норильск": [6865, 635, 802, 435],
    "Якутск": [5849, 480, 510, 578]
  };
  function applyRegion() {
    var r = el('engFreeRegion').value;
    if (r && REGIONS[r]) {
      el('engFreeH7').value = REGIONS[r][0];
      el('engFreeH10').value = REGIONS[r][1];
      el('engFreeH13').value = REGIONS[r][2];
      el('engFreeH16').value = REGIONS[r][3];
    }
  }
  function freeRun() {
    var Q = num('engFreeQ', 100), h7 = num('engFreeH7', 1500), h10 = num('engFreeH10', 1000), h13 = num('engFreeH13', 800), h16 = num('engFreeH16', 700);
    var cop = num('engFreeCop', 3.5), fan = num('engFreeF', 8) / 100, tar = num('engFreeTar', 8);
    if (!(Q > 0) || !(cop > 0) || fan < 0 || fan > 1 || tar < 0) { el('engFreeOut').textContent = 'Проверьте нагрузку, COP и тариф (положительные).'; return; }
    var eth = Q * (h7 * 1 + h10 * 0.85 + h13 * 0.6 + h16 * 0.3); /* кВт·ч тепла */
    var qBase = Q / cop; /* электрическая мощность компрессоров, кВт */
    var eel = eth / cop;
    var efan = fan * qBase * (h7 + h10 + h13 + h16); /* вентиляторы в часы фрикулинга не отключаются */
    var enet = Math.max(eel - efan, 0);
    var rub = enet * tar;
    el('engFreeOut').textContent = 'Отобрано тепла фрикулингом: ' + f(eth, 0) + ' кВт·ч/год · Сэкономлено электроэнергии компрессоров: ' + f(eel, 0) + ' кВт·ч/год (' + f(eel / 8760 / (Q / cop) * 100, 0) + ' % компрессорной мощности) · Чистая экономия с учётом вентиляторов: ' + f(enet, 0) + ' кВт·ч/год · Затраты вентиляторов за часы фрикулинга: ' + f(efan, 0) + ' кВт·ч/год · Экономия: ' + f(rub, 0) + ' ₽/год. Часы заполните по данным площадки (СП 131.13330 или метеостанция).';
  }

  /* 23. PUE */
  function pueRun() {
    var it = num('engPueIt', 1752000), cool = num('engPueCool', 876000), light = num('engPueLight', 35000), other = num('engPueOther', 87000), tar = num('engPueTar', 8);
    if (!(it > 0) || cool < 0 || light < 0 || other < 0 || tar < 0) { el('engPueOut').textContent = 'Проверьте данные (ИТ-нагрузка — положительная).'; return; }
    var tot = it + cool + light + other;
    var pue = tot / it;
    el('engPueOut').textContent = 'PUE: ' + f(pue, 2) + ' (категория по объёму измерений — см. ГОСТ Р ИСО/МЭК 30134-2) · Доля охлаждения: ' + f(cool / it * 100, 0) + ' % от ИТ · Стоимость охлаждения: ' + f(cool * tar, 0) + ' ₽/год · Всего электроэнергии: ' + f(tot, 0) + ' кВт·ч/год (' + f(tot * tar, 0) + ' ₽/год).';
  }

  /* 24. Ограждения и инфильтрация */
  function wallRun() {
    var A = num('engWallA', 200), U = num('engWallU', 0.35), dt = num('engWallDt', 10), V = num('engWallV', 500), n = num('engWallN', 0.5);
    if (A < 0 || U < 0 || dt < 0 || V < 0 || n < 0) { el('engWallOut').textContent = 'Проверьте данные (неотрицательные).'; return; }
    var qw = U * A * dt;
    var qi = 0.337 * n * V * dt;
    el('engWallOut').textContent = 'Через ограждения: ' + f(qw, 0) + ' Вт · Инфильтрация: ' + f(qi, 0) + ' Вт · Итого: ' + f((qw + qi) / 1000, 2) + ' кВт явной нагрузки. Для машинных залов ЦОД это обычно доли процента ИТ-нагрузки; критично для серверных в контуре здания и модульных решений.';
  }

  /* 25. Дренаж конденсата */
  function drainRun() {
    var Q = num('engDrainQ', 5), h = num('engDrainH', 24);
    if (!(Q > 0) || !(h > 0 && h <= 24)) { el('engDrainOut').textContent = 'Проверьте скрытую мощность и часы (1–24).'; return; }
    var lph = Q * 3600 / 2450;
    var lday = lph * h;
    var lyr = lday * 365;
    el('engDrainOut').textContent = 'Конденсат: ' + f(lph, 1) + ' л/ч · ' + f(lday, 0) + ' л/сутки · ' + f(lyr / 1000, 1) + ' м³/год. Дренаж: сифон обязателен, уклон 1–2 %; при DLC-зонах — вместе с локализацией протечек по СП 541.';
  }

  el('engPsyGo').addEventListener('click', psyRun);
  el('engTraceGo').addEventListener('click', traceRun);
  el('engPipeGo').addEventListener('click', pipeRun);
  el('engPumpGo').addEventListener('click', pumpRun);
  el('engExpGo').addEventListener('click', expRun);
  el('engKvsGoQ').addEventListener('click', kvsRunQ);
  el('engKvsGoK').addEventListener('click', kvsRunK);
  el('engFreeGo').addEventListener('click', freeRun);
  el('engFreeRegion').addEventListener('change', function () { applyRegion(); freeRun(); });
  el('engPueGo').addEventListener('click', pueRun);
  el('engWallGo').addEventListener('click', wallRun);
  el('engDrainGo').addEventListener('click', drainRun);
  
  applyRegion();
  psyRun(); traceRun(); pipeRun(); pumpRun(); expRun(); kvsRunQ(); freeRun(); pueRun(); wallRun(); drainRun();
})();
