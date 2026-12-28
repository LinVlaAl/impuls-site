"""Bound the standalone humidity and dew-point calculators during build."""
def correct_humidity(name, text):
    if name == 'html/08-инженерия.html':
        old = 'Точность ±0,3% RH в диапазоне −20…+50 °C — достаточна для инженерных оценок; для актов испытаний используйте поверенные приборы.'
        assert text.count(old) == 1, 'humidity note changed'
        text = text.replace(old, 'Оценочная модель насыщения над жидкой водой для температуры воздуха −20…+50 °C. При отрицательных температурах это не расчёт над льдом. Погрешность RH зависит также от измерений; фиксированная точность результата не гарантируется.')
        text = text.replace('placeholder="перекрывает RH"', 'placeholder="если заполнено, приоритет над RH"')
    if name != 'js/01-fmt.js':
        return text
    start = text.index('    function esSat(t)')
    end = text.index('    /* ---------- Фреоны:', start)
    assert text[start:end].count("addEventListener('click'") == 3
    replacement = r"""    function esSat(t) { return 6.112 * Math.exp(17.62 * t / (243.12 + t)); }
    function rhoSat(t) { return 216.7 * esSat(t) / (t + 273.15); }
    function humidityValue(id) {
      var s = document.getElementById(id).value.trim().replace(',', '.');
      return s === '' ? NaN : Number(s);
    }
    function humidityTemperature(t, out) {
      if (!isFinite(t) || t < -20 || t > 50) {
        out.textContent = 'Укажите температуру воздуха от −20 до +50 °C — диапазон этой оценочной модели.';
        return false;
      }
      return true;
    }
    function humidityDew(pv) {
      if (pv === 0) return 'При нулевом содержании пара конечная точка росы не определяется.';
      var g = Math.log(pv / 6.112);
      var td = 243.12 * g / (17.62 - g);
      if (td < -20 || td > 50) return 'Точка росы вне расчётного диапазона −20…+50 °C; численное значение не выводится.';
      return 'Точка росы ≈ ' + td.toFixed(1) + ' °C (над жидкой водой). ' +
        (td < 0 ? 'Для оценки инея требуется отдельный расчёт насыщения над льдом.' : 'На поверхностях холоднее точки росы возможна конденсация.');
    }
    function humidityAbsolute(t, a, out) {
      if (!isFinite(a) || a < 0) { out.textContent = 'Укажите неотрицательную абсолютную влажность, г/м³.'; return false; }
      var rs = rhoSat(t);
      if (a > rs * (1 + 1e-10)) {
        out.textContent = 'Введённая абсолютная влажность превышает насыщение (' + rs.toFixed(2) + ' г/м³). Проверьте исходные данные: модель ненасыщенного воздуха неприменима.';
        return false;
      }
      return true;
    }
    document.getElementById('engHumRhGo').addEventListener('click', function () {
      var out = document.getElementById('engHumOut');
      var t = humidityValue('engHumT'), rh = humidityValue('engHumRh');
      if (!humidityTemperature(t, out)) return;
      if (!isFinite(rh) || rh < 0 || rh > 100) { out.textContent = 'Укажите RH от 0 до 100 %.'; return; }
      var pv = rh / 100 * esSat(t);
      out.textContent = 'При ' + t + ' °C и ' + rh + ' % RH: абсолютная влажность ≈ ' + (rh / 100 * rhoSat(t)).toFixed(2) + ' г/м³; парциальное давление пара ≈ ' + pv.toFixed(2) + ' гПа. ' + humidityDew(pv);
    });
    document.getElementById('engHumAbsGo').addEventListener('click', function () {
      var out = document.getElementById('engHumOut');
      var t = humidityValue('engHumT'), a = humidityValue('engHumAbs');
      if (!humidityTemperature(t, out) || !humidityAbsolute(t, a, out)) return;
      out.textContent = 'При ' + t + ' °C и ' + a + ' г/м³: RH ≈ ' + (a / rhoSat(t) * 100).toFixed(1) + ' %. ' + humidityDew(a * (273.15 + t) / 216.7);
    });
    document.getElementById('engDewGo').addEventListener('click', function () {
      var out = document.getElementById('engDewOut');
      var t = humidityValue('engDewT');
      if (!humidityTemperature(t, out)) return;
      if (document.getElementById('engDewAbs').value.trim() !== '') {
        var a = humidityValue('engDewAbs');
        if (!humidityAbsolute(t, a, out)) return;
        out.textContent = 'По абсолютной влажности ' + a + ' г/м³ при ' + t + ' °C. ' + humidityDew(a * (273.15 + t) / 216.7);
        return;
      }
      var rh = humidityValue('engDewRh');
      if (!isFinite(rh) || rh < 0 || rh > 100) { out.textContent = 'Укажите RH от 0 до 100 % или абсолютную влажность.'; return; }
      out.textContent = 'При ' + t + ' °C и ' + rh + ' % RH. ' + humidityDew(rh / 100 * esSat(t));
    });
  }

"""
    return text[:start] + replacement + text[end:]
