// Kleine Bedienhilfen, ohne Messung (die steckt allein in assets/site.js). build.py bettet das ein.
(function (d) {
  // Menü schließen: Klick daneben oder Escape
  var m = d.querySelector('.menue');
  if (m) {
    d.addEventListener('click', function (e) { if (m.open && !m.contains(e.target)) m.open = false; });
    d.addEventListener('keydown', function (e) { if (e.key === 'Escape' && m.open) { m.open = false; m.querySelector('summary').focus(); } });
  }
  // Sprachangebot: passende Fassung zeigen, außer der Besucher hat schon selbst gewählt (Schlüssel fa_lang aus site.js)
  var hier = d.documentElement.lang, wahl = null;
  try { wahl = localStorage.getItem('fa_lang'); } catch (e) {}
  if (wahl === hier) return;
  var will = wahl ? [wahl] : (navigator.languages || [navigator.language || '']);
  var kurz = function (l) { return String(l).toLowerCase().split('-')[0]; };
  if (!wahl && kurz(will[0]) === kurz(hier)) return;
  var zeile = [].find.call(d.querySelectorAll('.angebot'), function (z) { return kurz(z.dataset.sprache) === kurz(will[0]); });
  if (!zeile) return;
  zeile.hidden = false;
  zeile.querySelector('button').addEventListener('click', function () {
    zeile.hidden = true;
    try { localStorage.setItem('fa_lang', hier); } catch (e) {}
  });
})(document);
