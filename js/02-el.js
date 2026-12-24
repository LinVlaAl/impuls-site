
(function () {
  'use strict';

  var BREAKERS = [6,10,13,16,20,25,32,40,50,63,80,100,125,160,200,250,315,400];
  var BTU = 3412.14, KCAL = 859.845;

  function el(id) { return document.getElementById(id); }
  function parseNum(v) {
    if (v == null) return 0;
    var n = parseFloat(String(v).replace(',', '.').replace(/\s/g, ''));
    return isFinite(n) && n > 0 ? n : 0;
  }
  function nf(n, d) { return n.toLocaleString('ru-RU', { minimumFractionDigits: d, maximumFractionDigits: d }); }
  function fmt(n, d) { return n.toFixed(d).replace('.', ','); }
  function esc(s) { return String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;'); }

  var SECTIONS = [
    { id: 'impRowsCompressor', title: 'Компрессор(ы)', hasStart: true },
    { id: 'impRowsFans', title: 'Вентиляторы (испаритель / внутренний блок)', hasStart: false },
    { id: 'impRowsCondenser', title: 'Конденсаторный блок (наружный)', hasStart: true },
    { id: 'impRowsAuto', title: 'Автоматика', hasStart: false },
    { id: 'impRowsHumid', title: 'Пароувлажнитель', hasStart: false }
  ];

  function addRow(containerId, hasStart, defName) {
    var c = el(containerId);
    var row = document.createElement('div');
    row.className = 'imp-crow';
    row.innerHTML =
      '<input class="imp-name" placeholder="' + defName + (c.children.length + 1) + '">' +
      '<input class="imp-num" data-kind="run" inputmode="decimal" placeholder="0">' +
      (hasStart ? '<input class="imp-num" data-kind="start" inputmode="decimal" placeholder="0">' : '<div class="imp-dash">—</div>') +
      '<input class="imp-num" data-kind="max" inputmode="decimal" placeholder="0">' +
      '<button class="imp-del" type="button" title="Удалить строку">×</button>';
    row.querySelector('.imp-del').addEventListener('click', function () { row.remove(); recalcCurrents(); });
    row.addEventListener('input', recalcCurrents);
    c.appendChild(row);
    recalcCurrents();
  }

  document.querySelectorAll('.imp-add').forEach(function (b) {
    b.addEventListener('click', function () {
      addRow(b.getAttribute('data-target'), b.getAttribute('data-start') === '1', b.getAttribute('data-name'));
    });
  });

  function sumSection(container) {
    var s = { run: 0, start: 0, max: 0 };
    container.querySelectorAll('.imp-crow').forEach(function (r) {
      var q = function (kind) { var e = r.querySelector('.imp-num[data-kind="' + kind + '"]'); return e ? parseNum(e.value) : 0; };
      s.run += q('run'); s.start += q('start'); s.max += q('max');
    });
    return s;
  }

  function computeCurrents() {
    var runAll = 0, maxAll = 0, startAll = 0, runRest = 0, maxRest = 0;
    SECTIONS.forEach(function (sec) {
      var s = sumSection(el(sec.id));
      runAll += s.run; maxAll += s.max;
      if (sec.hasStart) startAll += s.start;
      else { runRest += s.run; maxRest += s.max; }
    });
    var modeEl = document.querySelector('input[name="imp-startmode"]:checked');
    var mode = modeEl ? modeEl.value : 'run';
    var I_run = runAll, I_max = maxAll;
    var I_start = mode === 'only' ? startAll : mode === 'max' ? startAll + maxRest : startAll + runRest;

    var three = el('impPhase').value === '3';
    var U = three ? 400 : 230;
    var cos = Math.min(1, Math.max(0.1, parseNum(el('impCos').value) || 0.9));
    var k = three ? Math.sqrt(3) : 1;
    var pRun = k * U * cos * I_run / 1000;
    var pMax = k * U * cos * I_max / 1000;
    var pInner = k * U * cos * runRest / 1000;
    var br = I_max > 0 ? BREAKERS.find(function (b) { return b >= I_max; }) : null;

    return { I_run: I_run, I_max: I_max, I_start: I_start, pRun: pRun, pMax: pMax, pInner: pInner,
             breaker: br, mode: mode,
             phase: three ? '3 фазы, 400 В' : '1 фаза, 230 В', cos: cos };
  }

  function recalcCurrents() {
    var c = computeCurrents();
    el('impTRun').innerHTML = nf(c.I_run, 1) + ' <small>А</small>';
    el('impTRunP').textContent = '≈ ' + nf(c.pRun, 2) + ' кВт';
    el('impTMax').innerHTML = nf(c.I_max, 1) + ' <small>А</small>';
    el('impTMaxP').textContent = nf(c.pMax, 2);
    el('impTBreaker').textContent = c.breaker ? 'автомат: ' + c.breaker + ' А' : 'автомат: —';
    el('impTStart').innerHTML = nf(c.I_start, 1) + ' <small>А</small>';
    recalcQ();
  }

  function computeQ() {
    var unit = el('impQUnits').value;
    var conv = unit === 'btu' ? 1 / BTU : unit === 'kcal' ? 1 / KCAL : 1;
    var Qs = parseNum(el('impQSens').value) * conv;
    var Qf = parseNum(el('impQFull').value) * conv;
    var Pe = parseNum(el('impQPower').value);
    var Pfull = parseNum(el('impQPowerFull').value);
    var bad = (Qs > 0 && Qf > 0 && Qs > Qf + 1e-9) || (Qf > 0 && Pe > 0 && Qs - Pe < -1e-9);
    return { unit: unit, Qs: Qs, Qf: Qf, Pe: Pe, Pfull: Pfull, bad: bad,
             Qnet: Qs - Pe, Qlat: Qf - Qs,
             shr: Qf > 0 ? Qs / Qf : null,
             eer: Pfull > 0 ? Qf / Pfull : null,
             eerNet: Pfull > 0 && Qs - Pe > 0 ? (Qs - Pe) / Pfull : null };
  }

  function recalcQ() {
    var q = computeQ();
    el('impQErr').style.display = q.bad ? 'block' : 'none';
    function set(idMain, idExtra, kw) {
      if (kw > 0 && !q.bad) {
        el(idMain).innerHTML = nf(kw, 2) + ' <small>кВт</small>';
        el(idExtra).textContent = '≈ ' + nf(kw * BTU, 0) + ' BTU/h';
      } else {
        el(idMain).textContent = '—';
        el(idExtra).textContent = '';
      }
    }
    set('impRSens', 'impRSens2', q.Qs);
    set('impRFull', 'impRFull2', q.Qf);
    set('impRNet', 'impRNet2', q.Qnet);
    set('impRLat', 'impRLat2', q.Qlat);
    el('impRShr').textContent = (q.shr != null && !q.bad) ? nf(q.shr * 100, 1) + ' %' : '—';
    el('impREer').textContent = (q.eer != null && !q.bad) ? nf(q.eer, 2) : '—';
    el('impREer2').textContent = (q.eerNet != null && !q.bad)
      ? 'EER = полная / полное потребление · по чистой: ' + nf(q.eerNet, 2)
      : 'полная / полное потребление (укажите полное потребление)';
  }

  el('impBtnInner').addEventListener('click', function () {
    var c = computeCurrents();
    el('impQPower').value = c.pInner.toFixed(2).replace('.', ',');
    recalcQ();
  });
  el('impBtnFull').addEventListener('click', function () {
    var c = computeCurrents();
    el('impQPowerFull').value = c.pRun.toFixed(2).replace('.', ',');
    recalcQ();
  });

  el('impPhase').addEventListener('change', recalcCurrents);
  el('impCos').addEventListener('input', recalcCurrents);
  document.querySelectorAll('input[name="imp-startmode"]').forEach(function (r) { r.addEventListener('change', recalcCurrents); });
  ['impQSens', 'impQFull', 'impQPower', 'impQPowerFull'].forEach(function (id) { el(id).addEventListener('input', recalcQ); });
  el('impQUnits').addEventListener('change', recalcQ);

  /* ---------- 12. Скрытая холодопроизводительность по t° и влажности ---------- */
  function latPs(t) { return 6.112 * Math.exp(17.62 * t / (243.12 + t)); }
  function latW(t, rh, PkPa) { var pv = rh / 100 * latPs(t); return 622 * pv / (PkPa * 10 - pv); }
  function latH(t, wG) { return 1.006 * t + (wG / 1000) * (2501 + 1.805 * t); }
  function latDew(t, rh) { var g = Math.log(Math.max(rh, 0.1) / 100) + 17.62 * t / (243.12 + t); return 243.12 * g / (17.62 - g); }

  function latCompute() {
    var L = parseNum(el('impLatL').value);
    var t1 = parseFloat(el('impLatT1').value);
    var rh1 = parseFloat(el('impLatRh1').value);
    var P = parseFloat(el('impLatP').value) || 101.3;
    var mode = el('impLatMode').value === 'coil' ? 'coil' : 'io';
    var t2 = null, rh2 = null, tp = null, F = null, K = null, w2 = null, h2 = null;
    if (mode === 'io') {
      t2 = parseFloat(el('impLatT2').value);
      rh2 = parseFloat(el('impLatRh2').value);
      if (!(isFinite(t2) && rh2 >= 0 && rh2 <= 100)) return null;
    } else {
      tp = parseFloat(el('impLatTp').value);
      F = parseNum(el('impLatF').value);
      K = parseNum(el('impLatK').value);
      if (!(isFinite(tp) && F > 0 && K > 0)) return null;
    }
    if (!((L > 0) && isFinite(t1) && rh1 >= 0 && rh1 <= 100)) return null;
    var w1 = latW(t1, rh1, P), h1 = latH(t1, w1), td1 = latDew(t1, rh1);
    var E = null, ntU = null, dry = false;
    if (mode === 'coil') {
      var Gs = 353 / (273.15 + t1) * L / 3600;
      ntU = K * F / (Gs * 1005);
      E = 1 - Math.exp(-ntU);
      var wA = latW(tp, 100, P), hA = latH(tp, wA);
      if (tp >= td1) {
        dry = true;
        t2 = t1 - E * (t1 - tp);
        w2 = w1; h2 = latH(t2, w1);
      } else {
        h2 = h1 - E * (h1 - hA);
        w2 = w1 - E * (w1 - wA);
        t2 = (h2 - 2.501 * w2) / (1.006 + 0.001805 * w2);
      }
      rh2 = 100 * (w2 * P * 10 / (622 + w2)) / latPs(t2);
    } else {
      w2 = latW(t2, rh2, P); h2 = latH(t2, w2);
    }
    var rho = 353 / (273.15 + (t1 + t2) / 2);
    var qTot = rho * L * (h1 - h2) / 3600;
    var qSens = rho * 1.006 * L * (t1 - t2) / 3600;
    var qLat = qTot - qSens;
    if (dry) { qSens = qTot; qLat = 0; }
    var cond = rho * L * (w1 - w2) / 1000;
    var shr = qTot > 0 ? qSens / qTot : null;
    return { L: L, t1: t1, rh1: rh1, t2: t2, rh2: rh2, P: P, w1: w1, w2: w2, h1: h1, h2: h2,
             qTot: qTot, qSens: qSens, qLat: qLat, cond: cond, shr: shr,
             humidify: w2 > w1 + 1e-9, td1: td1, mode: mode, tp: tp, F: F, K: K, E: E, ntU: ntU, dry: dry };
  }

  el('impLatMode').addEventListener('change', function () {
    var coil = el('impLatMode').value === 'coil';
    el('impLatT2F').style.display = coil ? 'none' : '';
    el('impLatRh2F').style.display = coil ? 'none' : '';
    el('impLatCoil').style.display = coil ? '' : 'none';
  });

  el('impLatGo').addEventListener('click', function () {
    var out = el('impLatOut');
    var la = latCompute();
    if (!la) { out.textContent = 'Укажите расход, t° и RH входа, а также данные выхода (t°/RH) или поверхности (t°, F, K).'; return; }
    if (la.humidify) {
      out.textContent = 'Влага на выходе больше входа (w2 = ' + la.w2.toFixed(2) + ' > w1 = ' + la.w1.toFixed(2) + ' г/кг) — идёт увлажнение, а не осушение: скрытая мощность не отводится.';
      return;
    }
    var shrTxt = la.shr !== null ? ' (SHR ≈ ' + (la.shr * 100).toFixed(0) + ' %)' : '';
    var dewMsg = ' Точка росы входа ≈ ' + la.td1.toFixed(1) + ' °C — ' + (la.t2 < la.td1 ? 't° выхода ниже точки росы: влага конденсируется, скрытая часть неизбежна' : 't° выхода выше точки росы: конденсации нет');
    if (la.mode === 'coil') {
      var hdr = 'Поверхность: t_p = ' + la.tp.toFixed(1) + ' °C; F = ' + nf(la.F, 1) + ' м²; K = ' + nf(la.K, 0) + ' Вт/(м²·К); тепловой КПД ≈ ' + (la.E * 100).toFixed(0) + ' % (NTU = ' + la.ntU.toFixed(2) + '). ';
      if (la.dry) {
        out.textContent = hdr + (la.qSens <= 0.005 ? 'Поверхность не холоднее воздуха — охлаждения нет.' : 'Поверхность выше точки росы (' + la.td1.toFixed(1) + ' °C) — сухое охлаждение: скрытая = 0, конденсат = 0. Выход: t° ≈ ' + la.t2.toFixed(1) + ' °C, RH ≈ ' + la.rh2.toFixed(0) + ' %; явная ≈ ' + la.qSens.toFixed(2) + ' кВт.');
        return;
      }
      out.textContent = hdr + 'Выход: t° ≈ ' + la.t2.toFixed(1) + ' °C, RH ≈ ' + la.rh2.toFixed(0) + ' %; w: ' + la.w1.toFixed(2) + ' → ' + la.w2.toFixed(2) + ' г/кг; h: ' + la.h1.toFixed(1) + ' → ' + la.h2.toFixed(1) + ' кДж/кг. Полная ≈ ' + la.qTot.toFixed(2) + ' кВт; явная ≈ ' + la.qSens.toFixed(2) + ' кВт; СКРЫТАЯ ≈ ' + la.qLat.toFixed(2) + ' кВт' + shrTxt + '. Конденсат ≈ ' + la.cond.toFixed(1) + ' л/ч (' + (la.cond / 60).toFixed(2) + ' л/мин).' + dewMsg;
      return;
    }
    out.textContent = 'Влагосодержание: w1 = ' + la.w1.toFixed(2) + ' → w2 = ' + la.w2.toFixed(2) + ' г/кг; энтальпия: h1 = ' + la.h1.toFixed(1) + ' → h2 = ' + la.h2.toFixed(1) + ' кДж/кг. Полная мощность ≈ ' + la.qTot.toFixed(2) + ' кВт; явная ≈ ' + la.qSens.toFixed(2) + ' кВт; СКРЫТАЯ ≈ ' + la.qLat.toFixed(2) + ' кВт' + shrTxt + '. Конденсат ≈ ' + la.cond.toFixed(1) + ' л/ч (' + (la.cond / 60).toFixed(2) + ' л/мин).' + dewMsg;
  });

  /* ---------- 13. Теплообменник воздух–жидкость (этиленгликоль) ---------- */
  var GLY = {0:{cp:4.19,rho:999,fz:0,mu:1.31},20:{cp:3.96,rho:1033,fz:-9,mu:2.0},30:{cp:3.81,rho:1052,fz:-16,mu:2.9},35:{cp:3.73,rho:1062,fz:-21,mu:3.5},40:{cp:3.64,rho:1071,fz:-28,mu:4.2},50:{cp:3.47,rho:1090,fz:-37,mu:6.2},60:{cp:3.30,rho:1108,fz:-47,mu:9.0}};

  function hxCompute() {
    var L = parseNum(el('engHxL').value);
    var t1 = parseFloat(el('engHxT1').value);
    var rh1 = parseFloat(el('engHxRh1').value);
    var t2t = parseFloat(el('engHxT2').value);
    var W = parseNum(el('engHxW').value), H = parseNum(el('engHxH').value);
    var Nr = parseNum(el('engHxRows').value);
    var sf = parseNum(el('engHxSf').value), dm = parseNum(el('engHxDm').value), st = parseNum(el('engHxSt').value);
    var dtJ = parseFloat(el('engHxDtL').value);
    var conc = parseFloat(el('engHxConc').value);
    var Kset = parseNum(el('engHxK').value);
    var pa = Math.max(1, Math.round(parseNum(el('engHxPa').value) || 1));
    var P = 101.3;
    if (!(L > 0 && isFinite(t1) && rh1 >= 0 && rh1 <= 100 && W > 0 && H > 0 && Nr > 0 && sf > 0 && dm > 0 && st > 0 && dtJ > 0)) return null;
    if (!(t2t < t1)) return { fail: 'target' };
    var w1 = latW(t1, rh1, P), h1 = latH(t1, w1), td1 = latDew(t1, rh1);
    var Af = W * H / 1e6, vf = L / 3600 / Af;
    var depth = Nr * 0.022, Vol = Af * depth;
    var beta = 0.9 * (2 / (sf / 1000) + Math.PI * (dm / 1000) / ((st / 1000) * (sf / 1000)));
    var Fair = beta * Vol;
    var K = Kset > 0 ? Math.min(80, Kset) : Math.min(55, Math.max(15, 28 * Math.pow(vf / 2.5, 0.55)));
    var Gs = 353 / (273.15 + t1) * L / 3600;
    var ntU = K * Fair / (Gs * 1005);
    var E = 1 - Math.exp(-ntU);
    var f = function (p) {
      var wA = latW(p, 100, P), hA = latH(p, wA);
      var h2x = h1 - E * (h1 - hA), w2x = w1 - E * (w1 - wA);
      return (h2x - 2.501 * w2x) / (1.006 + 0.001805 * w2x);
    };
    var tp, dry, w2, h2, fail = null;
    var tPdry = t1 - (t1 - t2t) / E;
    if (tPdry >= td1) {
      tp = tPdry; dry = true; w2 = w1; h2 = latH(t2t, w1);
    } else {
      dry = false;
      var lo = t2t - 25, hi = td1;
      if (f(lo) > t2t + 0.02) fail = f(lo);
      else {
        var a = lo, b = hi;
        for (var i = 0; i < 60; i++) { var m = (a + b) / 2; if (f(m) < t2t) a = m; else b = m; }
        tp = (a + b) / 2;
        var wA = latW(tp, 100, P), hA = latH(tp, wA);
        h2 = h1 - E * (h1 - hA); w2 = w1 - E * (w1 - wA);
      }
    }
    if (fail !== null) return { fail: 'surface', t2max: fail, E: E, ntU: ntU, Fair: Fair, vf: vf, K: K, W: W, H: H, Nr: Nr };
    var pv2 = w2 * P * 10 / (622 + w2);
    var rh2 = 100 * pv2 / latPs(t2t);
    var rho = 353 / (273.15 + (t1 + t2t) / 2);
    var qTot = rho * L * (h1 - h2) / 3600;
    var qSens = rho * 1.006 * L * (t1 - t2t) / 3600;
    var qLat = qTot - qSens;
    if (dry) { qSens = qTot; qLat = 0; }
    var cond = rho * L * (w1 - w2) / 1000;
    var g = GLY[conc] || GLY[30];
    var Gl = qTot / (g.cp * dtJ);
    var Vl = Gl * 3600 / g.rho;
    var twIn = tp - dtJ / 2, twOut = tp + dtJ / 2;
    var rhoAir = 353 / (273.15 + t1);
    var dpAir = Nr * (2.2 + 6 / sf) * (rhoAir * vf * vf / 2);
    var di = dm / 1000 - 0.0007;
    var Nt = Math.max(1, Math.round(H / st)) * Nr;
    var Npar = Math.max(1, Nt / pa);
    var Aint = Npar * Math.PI * di * di / 4;
    var vInt = Vl / 3600 / Aint;
    var Re = g.rho * vInt * di / (g.mu / 1000);
    var lam = Re < 2300;
    var lamF = lam ? 64 / Math.max(Re, 1) : 0.316 / Math.pow(Math.max(Re, 2300), 0.25);
    var Lp = (W / 1000) * pa;
    var dpLiq = lamF * (Lp / di) * (g.rho * vInt * vInt / 2) * 1.3;
    return { L: L, t1: t1, rh1: rh1, t2t: t2t, W: W, H: H, Nr: Nr, sf: sf, dm: dm, st: st, P: P,
             w1: w1, h1: h1, td1: td1, Af: Af, vf: vf, depth: depth, Vol: Vol, beta: beta, Fair: Fair, K: K, Gs: Gs, ntU: ntU, E: E,
             tp: tp, dry: dry, w2: w2, h2: h2, rh2: rh2, qTot: qTot, qSens: qSens, qLat: qLat, cond: cond,
             conc: conc, cp: g.cp, rhoL: g.rho, fz: g.fz, dtJ: dtJ, Gl: Gl, Vl: Vl, twIn: twIn, twOut: twOut,
             pa: pa, dpAir: dpAir, dpLiq: dpLiq, vInt: vInt, Re: Re, lam: lam, di: di, Nt: Nt, Npar: Npar, Aint: Aint,
             freeze: twIn <= g.fz + 1 };
  }

  el('engHxGo').addEventListener('click', function () {
    var out = el('engHxOut');
    var r = hxCompute();
    if (!r) { out.textContent = 'Заполните расход, t°/RH входа, целевую t° выхода (ниже входной) и габариты теплообменника.'; return; }
    if (r.fail === 'target') { out.textContent = 'Целевая t° выхода должна быть ниже t° входа.'; return; }
    if (r.fail === 'surface') {
      out.textContent = 'Поверхности недостаточно: даже при температуре поверхности ' + r.t2max.toFixed(1) + ' °C (без конденсации) выход воздуха ≈ ' + r.t2max.toFixed(1) + ' °C — выше целевого ' + el('engHxT2').value + ' °C. Увеличьте число рядов, габариты или примите более высокую целевую t° (текущий КПД ε ≈ ' + (r.E * 100).toFixed(0) + ' %).';
      return;
    }
    out.textContent = 'Жидкость (ЭГ ' + r.conc + ' %): вход ' + r.twIn.toFixed(1) + ' °C / выход ' + r.twOut.toFixed(1) + ' °C (Δt ' + r.dtJ.toFixed(1) + ' К; средняя ≈ t° поверхности ' + r.tp.toFixed(1) + ' °C). Расход: ' + nf(r.Vl * 1000 / 60, 0) + ' л/мин ≈ ' + nf(r.Vl, 1) + ' м³/ч (' + nf(r.Gl * 3.6, 1) + ' т/ч). Мощность: полная ≈ ' + r.qTot.toFixed(2) + ' кВт (явная ≈ ' + r.qSens.toFixed(2) + ', скрытая ≈ ' + r.qLat.toFixed(2) + (r.dry ? ', сухой режим' : '') + '); конденсат ≈ ' + r.cond.toFixed(1) + ' л/ч. Выход воздуха: ' + r.t2t.toFixed(1) + ' °C / RH ≈ ' + r.rh2.toFixed(0) + ' %. КПД ε ≈ ' + (r.E * 100).toFixed(0) + ' % (NTU ' + r.ntU.toFixed(2) + '; F ' + nf(r.Fair, 0) + ' м²; v во фронте ' + r.vf.toFixed(2) + ' м/с; K ' + nf(r.K, 0) + ' Вт/(м²·К); сопротивление: воздух ≈ ' + nf(r.dpAir, 0) + ' Па (' + r.Nr + ' рядов), жидкость ≈ ' + nf(r.dpLiq / 1000, 2) + ' кПа (v в трубках ' + r.vInt.toFixed(2) + ' м/с, Re ' + nf(r.Re, 0) + (r.lam ? ', ламинарный' : ', турбулентный') + (r.dpLiq > 50000 ? ' — выше 50 кПа, проверьте напор насоса!' : '') + ')' + (r.freeze ? '. ВНИМАНИЕ: t° входа жидкости ' + r.twIn.toFixed(1) + ' °C ниже точки замерзания раствора (' + r.fz + ' °C) — повысьте концентрацию!' : '');
  });

  /* ---------- 14. Сопротивление воздушных фильтров ---------- */
  var FLTB = {
    g3p:{name:'G3 панельный', a:0.006, b:1.0e-6, k:3.5},
    g4p:{name:'G4 панельный', a:0.012, b:1.5e-6, k:3.5},
    g4b:{name:'G4 карманный', a:0.012, b:3.7e-5, k:3.5},
    m5b:{name:'M5 карманный', a:0.025, b:4.0e-5, k:3.0},
    f6b:{name:'F6 карманный', a:0.045, b:4.5e-5, k:2.7},
    f7b:{name:'F7 карманный', a:0.070, b:4.5e-5, k:2.7},
    f8b:{name:'F8 карманный', a:0.100, b:5.0e-5, k:2.7},
    f9b:{name:'F9 карманный', a:0.130, b:5.5e-5, k:2.7},
    e10:{name:'E10 компакт', a:0.18, b:3.0e-5, k:2.2},
    h13:{name:'H13 компакт (абсолют)', a:0.65, b:3.0e-6, k:2.0},
    h14:{name:'H14 компакт (абсолют)', a:0.90, b:3.0e-6, k:2.0}
  };

  var FLTSZ = {
    panel:{name:'Панельный', depths:[48,96], f:function (W,H,d) { return W*H*1.4; }},
    bag:{name:'Карманный', depths:[360,500,600], f:function (W,H,d) { return W*H*(2.5+d/34); }},
    compact:{name:'Кассетный (компакт, фольга)', depths:[96,146,292], f:function (W,H,d) { return W*H*d/15; }},
    hepa:{name:'Абсолютный mini-pleat', depths:[78,146,292,600], f:function (W,H,d) { return W*H*d/9; }},
    vcell:{name:'Клин (V-cell)', depths:[292,600], f:function (W,H,d) { return W*H*d/4.6; }}
  };
  var FLTCLS = {panel:['g3p','g4p'], bag:['g4b','m5b','f6b','f7b','f8b','f9b'],
                compact:['m5b','f6b','f7b','f8b','f9b','e10'], hepa:['e10','h13','h14'], vcell:['e10','h13','h14']};

  function fltCompute() {
    var L = parseNum(el('engFltL').value);
    var cl = el('engFltClass').value;
    var pt = parseNum(el('engFltPt').value) || 80;
    var bySize = el('engFltMode').value === 'size';
    var F = 0, sizeInfo = null;
    if (bySize) {
      var tp = el('engFltType').value;
      var dm2 = el('engFltDim').value.split('x');
      var W = parseFloat(dm2[0]), H = parseFloat(dm2[1]);
      var d = parseFloat(el('engFltDepth').value);
      var nSec = Math.max(1, Math.round(parseNum(el('engFltN').value) || 1));
      var sz = FLTSZ[tp];
      var Fu = sz.f(W / 1000, H / 1000, d);
      F = Fu * nSec;
      sizeInfo = { tp: tp, W: W, H: H, d: d, nSec: nSec, Fu: Fu, name: sz.name };
    } else {
      F = parseNum(el('engFltF').value);
    }
    if (!(L > 0 && F > 0 && FLTB[cl])) return null;
    var b = FLTB[cl];
    var q = L / F;
    var dp0 = b.a * q + b.b * q * q;
    var dpc = dp0 * b.k;
    var v = q / 3600;
    var disc = b.a * b.a + 4 * b.b * pt;
    var qRec = (-b.a + Math.sqrt(disc)) / (2 * b.b);
    var fRec = L / qRec;
    return { L: L, F: F, cl: cl, b: b, q: q, dp0: dp0, dpc: dpc, v: v, pt: pt, qRec: qRec, fRec: fRec, bySize: bySize, sizeInfo: sizeInfo };
  }

  el('engFltGo').addEventListener('click', function () {
    var out = el('engFltOut');
    var r = fltCompute();
    if (!r) { out.textContent = 'Укажите расход и площадь фильтрующего материала.'; return; }
    var ratio = r.fRec > r.F ? 'нужно ещё ×' + nf(r.fRec / r.F, 2) : 'запас ×' + nf(r.F / r.fRec, 2);
    var sizeTxt = '';
    var clsWarn = '';
    if (r.sizeInfo) {
      sizeTxt = ' · типоразмер: ' + r.sizeInfo.name.toLowerCase() + ' ' + r.sizeInfo.W + '×' + r.sizeInfo.H + '×' + r.sizeInfo.d + ' мм × ' + r.sizeInfo.nSec + ' шт (' + nf(r.sizeInfo.Fu, 2) + ' м²/шт)';
      if (FLTCLS[r.sizeInfo.tp] && FLTCLS[r.sizeInfo.tp].indexOf(r.cl) < 0) clsWarn = ' Тип фильтра не соответствует выбранному классу — проверьте.';
    }
    out.textContent = r.b.name + ' (L = ' + nf(r.L, 0) + ' м³/ч, площадь ' + nf(r.F, 1) + ' м²' + sizeTxt + '): начальное сопротивление ≈ ' + nf(r.dp0, 0) + ' Па (нагрузка ' + nf(r.q, 0) + ' м³/(ч·м²), скорость ' + nf(r.v, 2) + ' м/с); к моменту замены ≈ ' + nf(r.dpc, 0) + ' Па (×' + nf(r.b.k, 1) + ' от начального). Рекомендуемая площадь для ΔP ≤ ' + nf(r.pt, 0) + ' Па: ≈ ' + nf(r.fRec, 1) + ' м² — сейчас ' + nf(r.F, 1) + ' м² (' + ratio + ').' + clsWarn +
      (r.dp0 > 120 ? ' Начальное сопротивление выше 120 Па — вентилятор должен иметь запас по напору.' : '') +
      (r.b.b > 1e-5 && r.q > 1200 ? ' Высокая удельная нагрузка для карманного/компактного фильтра (обычно ≤ 1200 м³/(ч·м²)).' : '') +
      ((r.cl === 'h13' || r.cl === 'h14') && r.q > 600 ? ' Для абсолютных фильтров нормальная удельная нагрузка 250–600 м³/(ч·м²).' : '');
  });

  el('engFltMode').addEventListener('change', function () {
    var bySize = el('engFltMode').value === 'size';
    el('engFltF-f').style.display = bySize ? 'none' : '';
    el('engFltSize').style.display = bySize ? '' : 'none';
  });
  el('engFltType').addEventListener('change', function () {
    var sz = FLTSZ[el('engFltType').value];
    el('engFltDepth').innerHTML = sz.depths.map(function (d) { return '<option value="' + d + '"' + (d === sz.depths[0] ? ' selected' : '') + '>' + d + '</option>'; }).join('');
  });

  /* ---------- 15. ПИ/ПИД-регулятор ---------- */
  function pidCompute() {
    var byCurve = el('engPidMode').value === 'curve';
    var K, T, L;
    if (byCurve) {
      var du = parseNum(el('engPidDu').value);
      var dTv = parseNum(el('engPidDtV').value);
      var t0 = parseNum(el('engPidT0').value);
      var t63 = parseNum(el('engPidT63').value);
      if (!(du > 0 && dTv > 0 && t63 > t0)) return null;
      K = dTv / du; T = t63 - t0; L = t0;
    } else {
      K = parseNum(el('engPidK').value);
      T = parseNum(el('engPidT').value);
      L = parseNum(el('engPidL').value);
      if (!(K > 0 && T > 0 && L >= 0)) return null;
    }
    var isPid = el('engPidType').value === 'pid';
    var Ku = parseNum(el('engPidKu').value), Tu = parseNum(el('engPidTu').value);
    var lamSet = parseNum(el('engPidLam').value);
    var range = parseNum(el('engPidRange').value) || 50;
    var step = parseNum(el('engPidStep').value) || 1;
    var dur = parseNum(el('engPidDur').value) || 60;
    var lam = lamSet > 0 ? lamSet : 3 * L;
    var M = [];
    function addM(name, Kp, Ti, Td, color) { if (Kp > 0 && Ti > 0) M.push({ name: name, Kp: Kp, Ti: Ti, Td: Td, color: color }); }
    if (isPid) {
      addM('CHR 0 % (ПИД)', 0.6*T/(K*L), T, 0.5*L, '#2e7d32');
      addM('CHR 20 % (ПИД)', 1.2*T/(K*L), 2*L, 0.42*L, '#1565c0');
    } else {
      addM('CHR 0 % (ПИ)', 0.35*T/(K*L), 1.2*L, null, '#2e7d32');
      addM('CHR 20 % (ПИ)', 0.6*T/(K*L), L, null, '#1565c0');
    }
    addM('Лямбда/IMC (λ = ' + nf(lam, 1) + ' мин)', T/(K*(lam+L)), T, isPid ? 0.5*L : null, '#6a1b9a');
    if (Ku > 0 && Tu > 0) {
      if (isPid) addM('Циглер–Никольс (ПИД)', 0.6*Ku, Tu/2, Tu/8, '#e65100');
      else addM('Циглер–Никольс (ПИ)', 0.45*Ku, Tu/1.2, null, '#e65100');
    }
    if (!M.length) return null;
    var dt = Math.min(0.05, dur/1500);
    var n = Math.max(200, Math.round(dur/dt));
    var nShift = Math.max(1, Math.round(L/dt));
    var tStep = Math.min(5, dur/8);
    var curves = M.map(function (m) {
      var y = new Array(n).fill(0);
      var u = new Array(n).fill(0);
      var integ = 0, ePrev = 0, i, e, uu, ud, r;
      for (i = 1; i < n; i++) {
        r = (i*dt >= tStep) ? -step : 0;
        e = r - y[i-1];
        uu = m.Kp * e;
        integ += e*dt;
        uu += m.Kp/m.Ti*integ;
        if (m.Td) { uu += m.Kp*m.Td*(e - ePrev)/dt; ePrev = e; }
        u[i] = uu;
        ud = u[Math.max(0, i - nShift)];
        y[i] = y[i-1] + (-y[i-1] + K*ud)/T*dt;
      }
      var over = null;
      for (i = Math.round(tStep/dt); i < n; i++) {
        var dev = y[i] + step;
        if (dev < 0) over = Math.max(over || 0, -dev/step*100);
      }
      var tol = 0.02*step, lastOut = -1;
      for (i = Math.round(tStep/dt); i < n; i++) {
        if (Math.abs(y[i] + step) > tol) lastOut = i;
      }
      var tSet = lastOut < n - 1 ? (lastOut + 1)*dt : null;
      return { y: y, over: over, tSet: tSet };
    });
    return { K: K, T: T, L: L, M: M, curves: curves, step: step, dur: dur, range: range, isPid: isPid, byCurve: byCurve, dt: dt, n: n, tStep: tStep };
  }

  function pidDraw(d, cv) {
    if (!cv || !cv.getContext) return;
    var ctx = cv.getContext('2d');
    var W = cv.width, H = cv.height;
    ctx.clearRect(0, 0, W, H);
    ctx.font = '12px sans-serif';
    var ymin = -d.step, ymax = 0;
    d.curves.forEach(function (c) { c.y.forEach(function (v) { if (v < ymin) ymin = v; if (v > ymax) ymax = v; }); });
    ymin *= 1.15; ymax = Math.max(ymax, 0.05);
    var padL = 55, padR = 12, padT = 15, padB = 30;
    function X(i) { return padL + (W - padL - padR)*i/(d.n - 1); }
    function Y(v) { return padT + (H - padT - padB)*(ymax - v)/(ymax - ymin); }
    var k;
    ctx.strokeStyle = '#e0e0e0'; ctx.fillStyle = '#666'; ctx.lineWidth = 1;
    for (k = 0; k <= 5; k++) {
      var v = ymin + (ymax - ymin)*k/5, py = Y(v);
      ctx.beginPath(); ctx.moveTo(padL, py); ctx.lineTo(W - padR, py); ctx.stroke();
      ctx.fillText(nf(v, 1), 5, py + 4);
    }
    for (k = 0; k <= 6; k++) {
      var tx = padL + (W - padL - padR)*k/6;
      ctx.beginPath(); ctx.moveTo(tx, padT); ctx.lineTo(tx, H - padB); ctx.stroke();
      ctx.fillText(nf(d.dur*k/6, 0), tx - 12, H - padB + 16);
    }
    ctx.fillText('мин', W - padR - 28, H - padB + 16);
    ctx.strokeStyle = '#999'; ctx.setLineDash([4, 4]);
    ctx.beginPath(); ctx.moveTo(padL, Y(-d.step)); ctx.lineTo(W - padR, Y(-d.step)); ctx.stroke();
    ctx.setLineDash([]);
    d.curves.forEach(function (c, idx) {
      ctx.strokeStyle = d.M[idx].color; ctx.lineWidth = 1.6;
      ctx.beginPath();
      c.y.forEach(function (v, i) { if (i) ctx.lineTo(X(i), Y(v)); else ctx.moveTo(X(0), Y(v)); });
      ctx.stroke();
    });
  }

  function engPidRun() {
    var out = el('engPidOut');
    var d = pidCompute();
    if (!d) { out.textContent = 'Проверьте K, T, L (K > 0, T > 0, L ≥ 0) или данные кривой разгона.'; return; }
    var txt = 'Модель: K = ' + nf(d.K, 2) + ' °C/%, T = ' + nf(d.T, 1) + ' мин, L = ' + nf(d.L, 1) + ' мин' + (d.byCurve ? ' (из кривой разгона)' : '') + '. ';
    d.M.forEach(function (m, i) {
      var c = d.curves[i];
      txt += m.name + ': Kp = ' + nf(m.Kp, 1) + ' %/°C, Ti = ' + nf(m.Ti*60, 0) + ' с' + (m.Td ? ', Td = ' + nf(m.Td*60, 0) + ' с' : '') + ', Xp ≈ ' + nf(100/m.Kp, 1) + ' °C, перерег. ' + (c.over !== null ? nf(c.over, 0) + ' %' : 'нет') + ', установление ≈ ' + (c.tSet !== null ? nf(c.tSet, 1) + ' мин' : '> ' + nf(d.dur, 0) + ' мин') + '. ';
    });
    out.textContent = txt;
    el('engPidLegend').innerHTML = d.M.map(function (m) {
      return '<span style="color:' + m.color + '">■</span> ' + m.name;
    }).join(' &nbsp; ');
    pidDraw(d, el('engPidCv'));
  }
  el('engPidGo').addEventListener('click', engPidRun);
  engPidRun();

  el('engPidMode').addEventListener('change', function () {
    var byCurve = el('engPidMode').value === 'curve';
    ['engPidKF','engPidTF','engPidLF'].forEach(function (id) { el(id).style.display = byCurve ? 'none' : ''; });
    ['engPidCu','engPidCvW','engPidC0','engPidC3'].forEach(function (id) { el(id).style.display = byCurve ? '' : 'none'; });
  });

  addRow('impRowsCompressor', true, 'Компрессор');
  addRow('impRowsFans', false, 'Вентилятор');
  addRow('impRowsCondenser', true, 'Конденсаторный блок');
  addRow('impRowsAuto', false, 'Автоматика');
  addRow('impRowsHumid', false, 'Пароувлажнитель');

  /* ---------- отчёты ---------- */
  function collectRows(sec) {
    var out = [];
    el(sec.id).querySelectorAll('.imp-crow').forEach(function (r, i) {
      var name = r.querySelector('.imp-name').value.trim() || ('строка ' + (i + 1));
      var q = function (kind) { var e = r.querySelector('.imp-num[data-kind="' + kind + '"]'); return e ? parseNum(e.value) : null; };
      out.push({ name: name, run: q('run'), start: sec.hasStart ? q('start') : null, max: q('max') });
    });
    return out;
  }

  function gatherData() {
    var c = computeCurrents();
    var q = computeQ();
    var unitName = { kw: 'кВт', btu: 'BTU/h', kcal: 'ккал/ч' }[q.unit];
    var modeText = { run: 'пусковые + рабочие остальных', max: 'пусковые + максимальные остальных', only: 'только пусковые' }[c.mode];
    var secs = SECTIONS.map(function (s) { return { title: s.title, hasStart: s.hasStart, rows: collectRows(s) }; });
    var raw = {
      sens: el('impQSens').value.trim() || '—',
      full: el('impQFull').value.trim() || '—',
      power: el('impQPower').value.trim() || '—',
      powerFull: el('impQPowerFull').value.trim() || '—'
    };
    return { c: c, q: q, lat: latCompute(), unitName: unitName, modeText: modeText, secs: secs, raw: raw, date: new Date().toLocaleString('ru-RU') };
  }

  function buildText(d) {
    var L = [];
    L.push('ТМ «ИМПУЛЬС» — РАСЧЁТ ПОТРЕБЛЕНИЯ И ХОЛОДОПРОИЗВОДИТЕЛЬНОСТИ КОНДИЦИОНЕРА');
    L.push('Дата: ' + d.date);
    L.push('');
    L.push('СЕТЬ: ' + d.c.phase + ', cos ф = ' + d.c.cos.toFixed(2));
    L.push('');
    L.push('КОМПОНЕНТЫ И ТОКИ, А');
    d.secs.forEach(function (sec) {
      L.push('');
      L.push(sec.title + ':');
      if (!sec.rows.length) L.push('  (нет данных)');
      sec.rows.forEach(function (r, i) {
        var s = '  ' + (i + 1) + '. ' + r.name + ':';
        s += ' рабочий ' + (r.run !== null ? fmt(r.run, 1) : '—');
        if (sec.hasStart) s += ', пусковой ' + (r.start !== null ? fmt(r.start, 1) : '—');
        s += ', максимальный ' + (r.max !== null ? fmt(r.max, 1) : '—') + ' А';
        L.push(s);
      });
    });
    L.push('');
    L.push('ИТОГИ ПО ТОКАМ');
    L.push('  Рабочий ток: ' + fmt(d.c.I_run, 1) + ' А (ок. ' + fmt(d.c.pRun, 2) + ' кВт)');
    L.push('  Максимальный ток: ' + fmt(d.c.I_max, 1) + ' А (ок. ' + fmt(d.c.pMax, 2) + ' кВт; рекомендуемый автомат: ' + (d.c.breaker ? d.c.breaker + ' А' : '—') + ')');
    L.push('  Пусковой ток: ' + fmt(d.c.I_start, 1) + ' А (формула: ' + d.modeText + ')');
    L.push('');
    L.push('ХОЛОДОПРОИЗВОДИТЕЛЬНОСТЬ (ввод в ' + d.unitName + ')');
    L.push('  Явная (sensible): ' + d.raw.sens + ' ' + d.unitName);
    L.push('  Полная (total): ' + d.raw.full + ' ' + d.unitName);
    L.push('  Потребление внутренних потребителей: ' + d.raw.power + ' ' + d.unitName);
    L.push('  Полное потребление (для EER): ' + d.raw.powerFull + ' ' + d.unitName);
    L.push('');
    L.push('РЕЗУЛЬТАТЫ');
    var line = function (kw) { return (kw > 0 && !d.q.bad) ? fmt(kw, 2) + ' кВт (ок. ' + nf(kw * BTU, 0) + ' BTU/h)' : '—'; };
    L.push('  Явная: ' + line(d.q.Qs));
    L.push('  Полная: ' + line(d.q.Qf));
    L.push('  Чистая (явная - потребление внутренних): ' + line(d.q.Qnet));
    L.push('  Скрытая (полная - явная): ' + line(d.q.Qlat));
    L.push('  Доля явной теплоты (SHR): ' + (d.q.shr != null && !d.q.bad ? fmt(d.q.shr * 100, 1) + ' %' : '—'));
    L.push('  EER (полная / полное потребление): ' + (d.q.eer != null && !d.q.bad ? fmt(d.q.eer, 2) : '—'));
    L.push('  EER по чистой: ' + (d.q.eerNet != null && !d.q.bad ? fmt(d.q.eerNet, 2) : '—'));
    if (d.lat) {
      L.push('');
      L.push('СКРЫТАЯ ХОЛОДОПРОИЗВОДИТЕЛЬНОСТЬ (по t° и влажности)');
      L.push('  Расход: ' + nf(d.lat.L, 0) + ' м³/ч; вход ' + fmt(d.lat.t1, 1) + ' °C / ' + fmt(d.lat.rh1, 0) + ' %; P = ' + fmt(d.lat.P, 1) + ' кПа');
      if (d.lat.mode === 'coil') {
        L.push('  Поверхность: t_p = ' + fmt(d.lat.tp, 1) + ' °C; F = ' + nf(d.lat.F, 1) + ' м²; K = ' + nf(d.lat.K, 0) + ' Вт/(м²·К); тепловой КПД ' + fmt(d.lat.E * 100, 0) + ' % (NTU = ' + fmt(d.lat.ntU, 2) + ')');
        L.push('  Выход (расчётный): ' + fmt(d.lat.t2, 1) + ' °C / ' + fmt(d.lat.rh2, 0) + ' %' + (d.lat.dry ? ' — поверхность сухая, скрытая = 0' : ''));
      } else {
        L.push('  Выход: ' + fmt(d.lat.t2, 1) + ' °C / ' + fmt(d.lat.rh2, 0) + ' %');
      }
      if (d.lat.humidify) {
        L.push('  Влага растёт (w2 > w1) — увлажнение, осушения нет.');
      } else {
        L.push('  w: ' + fmt(d.lat.w1, 2) + ' → ' + fmt(d.lat.w2, 2) + ' г/кг; h: ' + fmt(d.lat.h1, 1) + ' → ' + fmt(d.lat.h2, 1) + ' кДж/кг');
        L.push('  Точка росы входа: ' + fmt(d.lat.td1, 1) + ' °C (t° выхода ' + fmt(d.lat.t2, 1) + ' °C — ' + (d.lat.t2 < d.lat.td1 ? 'ниже точки росы, осушение' : 'выше точки росы, без осушения') + ')');
        L.push('  Полная: ' + fmt(d.lat.qTot, 2) + ' кВт; явная: ' + fmt(d.lat.qSens, 2) + ' кВт; СКРЫТАЯ: ' + fmt(d.lat.qLat, 2) + ' кВт');
        L.push('  Конденсат: ' + fmt(d.lat.cond, 1) + ' л/ч');
      }
    }
    if (d.q.bad) { L.push(''); L.push('  ВНИМАНИЕ: введённые данные противоречивы (см. предупреждение в калькуляторе).'); }
    L.push('');
    L.push('Примечание: в потребление для чистой холодопроизводительности включаются потребители,');
    L.push('рассеивающие тепло в поток воздуха (вентиляторы испарителя, автоматика, пароувлажнитель).');
    return L.join('\r\n');
  }

  el('impBtnTxt').addEventListener('click', function () {
    var blob = new Blob(['\ufeff' + buildText(gatherData())], { type: 'text/plain;charset=utf-8' });
    var url = URL.createObjectURL(blob);
    var a = document.createElement('a');
    a.href = url;
    a.download = 'raschet_konditsionera.txt';
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(function () { URL.revokeObjectURL(url); }, 1000);
  });

  function buildReportHtml(d) {
    var f1 = function (n) { return n === null ? '—' : fmt(n, 1); };
    var h = '';
    h += '<h1>ТМ «Импульс» — расчёт потребления и холодопроизводительности кондиционера</h1>';
    h += '<p class="rdate">Дата: ' + d.date + '</p>';
    h += '<h3>Сеть</h3><p>' + d.c.phase + ', cos φ = ' + d.c.cos.toFixed(2) + '</p>';
    h += '<h3>Компоненты и токи, А</h3>';
    d.secs.forEach(function (sec) {
      h += '<p><b>' + esc(sec.title) + '</b></p>';
      if (!sec.rows.length) { h += '<p><i>нет данных</i></p>'; return; }
      h += '<table><tr><th>Наименование</th><th>Рабочий</th><th>Пусковой</th><th>Максимальный</th></tr>';
      sec.rows.forEach(function (r) {
        h += '<tr><td>' + esc(r.name) + '</td>'
           + '<td class="imp-num">' + f1(r.run) + '</td>'
           + '<td class="imp-num">' + (sec.hasStart ? f1(r.start) : '—') + '</td>'
           + '<td class="imp-num">' + f1(r.max) + '</td></tr>';
      });
      h += '</table>';
    });
    h += '<h3>Итоги по токам</h3>';
    h += '<div class="imp-big">Рабочий ток: ' + fmt(d.c.I_run, 1) + ' А (≈ ' + fmt(d.c.pRun, 2) + ' кВт)</div>';
    h += '<div class="imp-big">Максимальный ток: ' + fmt(d.c.I_max, 1) + ' А (≈ ' + fmt(d.c.pMax, 2) + ' кВт; рекомендуемый автомат: ' + (d.c.breaker ? d.c.breaker + ' А' : '—') + ')</div>';
    h += '<div class="imp-big">Пусковой ток: ' + fmt(d.c.I_start, 1) + ' А (формула: ' + d.modeText + ')</div>';
    h += '<h3>Холодопроизводительность</h3>';
    h += '<p>Ввод: явная ' + d.raw.sens + ' ' + d.unitName + ', полная ' + d.raw.full + ' ' + d.unitName
       + ', потребление внутренних: ' + d.raw.power + ' ' + d.unitName
       + ', полное потребление: ' + d.raw.powerFull + ' ' + d.unitName + '</p>';
    if (d.q.bad) h += '<p><b>ВНИМАНИЕ: введённые данные противоречивы (явная превышает полную или чистая отрицательна).</b></p>';
    h += '<table><tr><th>Параметр</th><th>кВт</th><th>BTU/h</th></tr>';
    var row = function (t, kw) {
      var ok = kw > 0 && !d.q.bad;
      h += '<tr><td>' + t + '</td><td class="imp-num">' + (ok ? fmt(kw, 2) : '—') + '</td><td class="imp-num">' + (ok ? nf(kw * BTU, 0) : '—') + '</td></tr>';
    };
    row('Явная (sensible)', d.q.Qs);
    row('Полная (total)', d.q.Qf);
    row('Чистая (net) = явная − потребление внутренних', d.q.Qnet);
    row('Скрытая (latent) = полная − явная', d.q.Qlat);
    h += '</table>';
    h += '<p>SHR: ' + (d.q.shr != null && !d.q.bad ? fmt(d.q.shr * 100, 1) + ' %' : '—')
       + ' · EER (полная / полное потребление): ' + (d.q.eer != null && !d.q.bad ? fmt(d.q.eer, 2) : '—')
       + ' · EER по чистой: ' + (d.q.eerNet != null && !d.q.bad ? fmt(d.q.eerNet, 2) : '—') + '</p>';
    if (d.lat) {
      h += '<h3>Скрытая холодопроизводительность (по t° и влажности)</h3>';
      h += '<p>Расход: ' + nf(d.lat.L, 0) + ' м³/ч; вход ' + fmt(d.lat.t1, 1) + ' °C / ' + fmt(d.lat.rh1, 0) + ' % RH; P = ' + fmt(d.lat.P, 1) + ' кПа</p>';
      if (d.lat.mode === 'coil') {
        h += '<p>Поверхность: t_p = ' + fmt(d.lat.tp, 1) + ' °C; F = ' + nf(d.lat.F, 1) + ' м²; K = ' + nf(d.lat.K, 0) + ' Вт/(м²·К); тепловой КПД ' + fmt(d.lat.E * 100, 0) + ' % (NTU = ' + fmt(d.lat.ntU, 2) + ')</p>';
        h += '<p>Выход (расчётный): ' + fmt(d.lat.t2, 1) + ' °C / ' + fmt(d.lat.rh2, 0) + ' % RH' + (d.lat.dry ? ' — поверхность сухая, скрытая = 0' : '') + '</p>';
      } else {
        h += '<p>Выход: ' + fmt(d.lat.t2, 1) + ' °C / ' + fmt(d.lat.rh2, 0) + ' % RH</p>';
      }
      if (d.lat.humidify) {
        h += '<p>Влага на выходе больше входа (w2 = ' + d.lat.w2.toFixed(2) + ' > w1 = ' + d.lat.w1.toFixed(2) + ' г/кг) — увлажнение, осушения нет.</p>';
      } else {
        h += '<table><tr><th>Параметр</th><th>Значение</th></tr>';
        h += '<tr><td>Влагосодержание w1 → w2</td><td class="imp-num">' + fmt(d.lat.w1, 2) + ' → ' + fmt(d.lat.w2, 2) + ' г/кг</td></tr>';
        h += '<tr><td>Энтальпия h1 → h2</td><td class="imp-num">' + fmt(d.lat.h1, 1) + ' → ' + fmt(d.lat.h2, 1) + ' кДж/кг</td></tr>';
        h += '<tr><td>Точка росы входа</td><td class="imp-num">' + fmt(d.lat.td1, 1) + ' °C</td></tr>';
        h += '<tr><td>Полная мощность</td><td class="imp-num">' + fmt(d.lat.qTot, 2) + ' кВт</td></tr>';
        h += '<tr><td>Явная мощность</td><td class="imp-num">' + fmt(d.lat.qSens, 2) + ' кВт</td></tr>';
        h += '<tr><td>СКРЫТАЯ мощность</td><td class="imp-num">' + fmt(d.lat.qLat, 2) + ' кВт</td></tr>';
        h += '<tr><td>Конденсат</td><td class="imp-num">' + fmt(d.lat.cond, 1) + ' л/ч</td></tr>';
        h += '</table>';
      }
    }
    h += '<p class="rnote">Примечание: в потребление для чистой холодопроизводительности включаются потребители, рассеивающие тепло в поток воздуха (вентиляторы испарителя, автоматика, пароувлажнитель). Компрессор и наружный конденсаторный блок не вычитаются.</p>';
    return h;
  }

  el('impBtnPdf').addEventListener('click', function () {
    el('impReport').innerHTML = buildReportHtml(gatherData());
    document.body.classList.add('imp-print');
    window.print();
  });
  window.addEventListener('afterprint', function () { document.body.classList.remove('imp-print'); });
})();
