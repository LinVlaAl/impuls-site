
/* ---------- Готовые буклеты (PDF) ---------- */
var BLT_PDF = {
  'ir-12': 'brochures/impuls_ir12_brochure.pdf',
  'ir-25': 'brochures/impuls_ir25_brochure.pdf',
  'ir-30': 'brochures/impuls_ir30_brochure.pdf',
  'ir-40': 'brochures/impuls_ir40_brochure.pdf',
  'ir-50': 'brochures/impuls_ir50_brochure.pdf',
  'ir-60': 'brochures/impuls_ir60_brochure.pdf',
  's-05': 'brochures/impuls_s05_brochure.pdf',
  's-07': 'brochures/impuls_s07_brochure.pdf',
  's-12': 'brochures/impuls_s12_brochure.pdf',
  's-17': 'brochures/impuls_s17_brochure.pdf',
  's-20': 'brochures/impuls_s20_brochure.pdf',
  'l-25': 'brochures/impuls_l25_brochure.pdf',
  'l-30': 'brochures/impuls_l30_brochure.pdf',
  'l-35': 'brochures/impuls_l35_brochure.pdf',
  'l-40': 'brochures/impuls_l40_brochure.pdf',
  'l-45': 'brochures/impuls_l45_brochure.pdf',
  'l-50': 'brochures/impuls_l50_brochure.pdf',
  'l-60': 'brochures/impuls_l60_brochure.pdf',
  'l-65': 'brochures/impuls_l65_brochure.pdf',
  'l-70': 'brochures/impuls_l70_brochure.pdf',
  'l-80': 'brochures/impuls_l80_brochure.pdf',
  'l-90': 'brochures/impuls_l90_brochure.pdf',
  'l-100': 'brochures/impuls_l100_brochure.pdf',
  'l-110': 'brochures/impuls_l110_brochure.pdf',
  'l-120': 'brochures/impuls_l120_brochure.pdf'
};
document.addEventListener('click', function (e) {
  var btn = e.target.closest ? e.target.closest('.blt-dl') : null;
  if (!btn) return;
  var u = BLT_PDF[btn.getAttribute('data-bl')];
  if (!u) return;
  var a = document.createElement('a');
  a.href = u;
  a.download = btn.getAttribute('data-fn') || 'буклет.pdf';
  document.body.appendChild(a);
  a.click();
  a.remove();
});
