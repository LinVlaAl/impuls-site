"""Dependency-free source/build regression checks: python tests/test_site_corrections.py."""
from pathlib import Path
import json
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
subprocess.run([sys.executable, str(ROOT / 'build.py')], check=True)
text = (ROOT / 'index.html').read_text(encoding='utf-8')
for phrase in ['2N в одном ящике', '2N в ящике', 'Бозон — запаздывание', 'ρ = Квант/', 'пускает холодный воздух прямо в горячий коридор', '6 × Бозон-60 (60,2 кВт)']:
    assert phrase not in text, phrase
for phrase in ['!r.sensOk', 'r.guarKw / meta.qNeed', 'r.sensKw / meta.qs', 'var qs = qNeed * shr;', 'function surveyHasValues()', 'if (!contact)', 'window.impulPriceOf = priceOf;', 'while (c && c !== n)', 'if (!serverBase()) return;', 'guaranteed: guaranteed.toFixed(2)']:
    assert phrase in text, phrase
assert len(re.findall(r'rel=["\x27]manifest', text)) == 1
assert text.count('class="kvant-pdf"') == 4  # Model table; shared catalog uses doc-link.
assert 'id="documentRegistry"' in text
assert text.count('class="card doc-model"') == 29
assert len(list((ROOT / 'brochures').glob('*.pdf'))) == 29
start = text.index('[', text.index('var QUIZ_SETS'))
sets, _ = json.JSONDecoder().raw_decode(text[start:])
for variant in sets:
    for question in variant['questions']:
        assert 0 <= question['a'] < len(question['o'])
        assert 'ящике' not in str(question)
assert (ROOT / 'sw.js').is_file()
print('PASS: print/selection logic, source corrections, quiz, manifest and brochure references')
