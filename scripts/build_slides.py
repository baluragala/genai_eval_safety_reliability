"""Bundle deck/project/slides/*.html into one browser-playable page for GitHub Pages.

Usage: python scripts/build_slides.py      -> writes docs/index.html (+ docs/.nojekyll)

Keys: → / Space / PageDown next · ← / PageUp prev · Home / End · N notes · O overview · F fullscreen
"""
import html
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
DECK = ROOT / "deck" / "project"
OUT = ROOT / "docs"

TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>__TITLE__</title>
__FONTS__
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html, body { height: 100%; background: #0B1117; overflow: hidden; }
  body { font-family: 'IBM Plex Sans', Arial, sans-serif; }
  #stage { position: fixed; inset: 0; display: flex; align-items: center; justify-content: center; }
  #deck { position: relative; width: 1920px; height: 1080px; flex: none; transform-origin: center center; }
  #deck > section { position: absolute; inset: 0; width: 1920px; height: 1080px; overflow: hidden;
    opacity: 0; visibility: hidden; transition: opacity .35s ease, visibility 0s linear .35s; }
  #deck > section.active { opacity: 1; visibility: visible; transition: opacity .35s ease; }
  #deck > section aside { display: none; }
  /* Tables: card-style rows to match the deck's light (#F6F4EF) and dark (#16202A) slides. */
  section table { width: 100%; border-collapse: separate; border-spacing: 0; table-layout: fixed;
    background: #FFFDF8; border: 1px solid #E2DDD2; border-radius: 8px; overflow: hidden; line-height: 1.35; }
  section th { text-align: left; font-family: 'JetBrains Mono', 'Courier New', monospace; font-size: 20px;
    font-weight: 600; letter-spacing: 2px; text-transform: uppercase; color: #B8471A; background: #EFEBE2;
    padding: 18px 28px; border-bottom: 2px solid #B8471A; }
  section td { padding: 20px 28px; vertical-align: top; border-top: 1px solid #E2DDD2; }
  section tr:nth-child(2) td { border-top: none; }
  section tr:nth-child(odd) td { background: #FAF7F1; }
  section td:first-child { font-weight: 600; }
  section[style*="#16202A"] table { background: #1D2934; border-color: #33414F; }
  section[style*="#16202A"] th { background: #24323F; color: #F0955E; border-bottom-color: #F0955E; }
  section[style*="#16202A"] td { border-top-color: #33414F; }
  section[style*="#16202A"] tr:nth-child(odd) td { background: #202D39; }
  #bar { position: fixed; left: 0; bottom: 0; height: 4px; background: #F0955E; transition: width .3s; z-index: 5; }
  #hud { position: fixed; right: 16px; bottom: 12px; display: flex; gap: 8px; align-items: center; z-index: 6;
    font: 13px 'JetBrains Mono', monospace; color: #A9B4BE; opacity: 0; transition: opacity .3s; }
  body.mouse #hud, #hud:hover { opacity: 1; }
  #hud button { background: rgba(22,32,42,.85); color: #EDEAE3; border: 1px solid #33414F; border-radius: 4px;
    padding: 6px 10px; font: inherit; cursor: pointer; }
  #hud button:hover { border-color: #F0955E; }
  #hud span { background: rgba(22,32,42,.85); padding: 6px 10px; border-radius: 4px; }
  #notes { position: fixed; left: 0; right: 0; bottom: 0; max-height: 34vh; overflow: auto; z-index: 4;
    background: rgba(11,17,23,.94); color: #EDEAE3; padding: 18px 28px 40px; font-size: 17px; line-height: 1.5;
    border-top: 2px solid #F0955E; display: none; }
  body.notes #notes { display: block; }
  #notes h4 { font: 12px 'JetBrains Mono', monospace; letter-spacing: 2px; text-transform: uppercase;
    color: #F0955E; margin-bottom: 8px; }
  #overview { position: fixed; inset: 0; z-index: 10; background: #0B1117; overflow: auto; padding: 32px;
    display: none; grid-template-columns: repeat(auto-fill, minmax(300px, 1fr)); gap: 20px; align-content: start; }
  body.overview #overview { display: grid; }
  .thumb { cursor: pointer; border: 2px solid transparent; border-radius: 4px; overflow: hidden; background: #16202A; }
  .thumb.current { border-color: #F0955E; }
  .thumb:hover { border-color: #A9B4BE; }
  .thumb .frame { position: relative; width: 100%; aspect-ratio: 16 / 9; overflow: hidden; }
  .thumb .frame > div { position: absolute; top: 0; left: 0; width: 1920px; height: 1080px; transform-origin: 0 0; pointer-events: none; }
  .thumb .frame section { width: 1920px; height: 1080px; }
  .thumb .frame aside { display: none; }
  .thumb p { font: 12px 'JetBrains Mono', monospace; color: #A9B4BE; padding: 8px 10px; white-space: nowrap;
    overflow: hidden; text-overflow: ellipsis; }
  @media print {
    @page { size: 1920px 1080px; margin: 0; }
    html, body { overflow: visible; height: auto; background: none; }
    #stage { position: static; display: block; }
    #deck { transform: none !important; width: auto; height: auto; }
    #deck > section { position: relative; opacity: 1; visibility: visible; page-break-after: always; }
    #hud, #bar, #notes, #overview { display: none !important; }
  }
</style>
</head>
<body>
<div id="stage"><div id="deck">
__SLIDES__
</div></div>
<div id="bar"></div>
<div id="notes"><h4>Speaker notes</h4><div id="notes-body"></div></div>
<div id="overview"></div>
<div id="hud">
  <button id="b-prev" title="Previous (←)">‹</button>
  <span id="count"></span>
  <button id="b-next" title="Next (→)">›</button>
  <button id="b-notes" title="Speaker notes (N)">Notes</button>
  <button id="b-over" title="Overview (O)">Grid</button>
  <button id="b-full" title="Fullscreen (F)">⛶</button>
</div>
<script>
(function () {
  var deck = document.getElementById('deck');
  var slides = Array.prototype.slice.call(deck.children);
  var n = slides.length, cur = 0;
  var bar = document.getElementById('bar'), count = document.getElementById('count');
  var notesBody = document.getElementById('notes-body'), overview = document.getElementById('overview');

  function fit() {
    var s = Math.min(window.innerWidth / 1920, window.innerHeight / 1080);
    deck.style.transform = 'scale(' + s + ')';
  }

  function go(i, fromHash) {
    i = Math.max(0, Math.min(n - 1, i));
    slides[cur].classList.remove('active');
    cur = i;
    slides[cur].classList.add('active');
    count.textContent = (cur + 1) + ' / ' + n;
    bar.style.width = ((cur + 1) / n * 100) + '%';
    var aside = slides[cur].querySelector('aside');
    notesBody.textContent = aside ? aside.textContent.trim() : '(no notes)';
    var thumbs = overview.children;
    for (var t = 0; t < thumbs.length; t++) thumbs[t].classList.toggle('current', t === cur);
    if (!fromHash) history.replaceState(null, '', '#' + slides[cur].id);
  }

  function fromHash() {
    var h = decodeURIComponent(location.hash.slice(1));
    if (!h) return 0;
    if (/^\\d+$/.test(h)) return parseInt(h, 10) - 1;
    for (var i = 0; i < n; i++) if (slides[i].id === h) return i;
    return 0;
  }

  function toggle(cls) { document.body.classList.toggle(cls); if (cls === 'overview') scaleThumbs(); }

  function fullscreen() {
    if (!document.fullscreenElement) document.documentElement.requestFullscreen && document.documentElement.requestFullscreen();
    else document.exitFullscreen && document.exitFullscreen();
  }

  // Overview grid: live, scaled clones of each slide.
  slides.forEach(function (s, i) {
    var t = document.createElement('div'); t.className = 'thumb';
    var f = document.createElement('div'); f.className = 'frame';
    var inner = document.createElement('div');
    var c = s.cloneNode(true); c.removeAttribute('id'); c.className = '';
    inner.appendChild(c); f.appendChild(inner); t.appendChild(f);
    var h = s.querySelector('h1, h2');
    var p = document.createElement('p');
    p.textContent = (i + 1) + '. ' + (h ? h.textContent.trim() : s.id);
    t.appendChild(p);
    t.onclick = function () { go(i); document.body.classList.remove('overview'); };
    overview.appendChild(t);
  });
  function scaleThumbs() {
    var thumbs = overview.querySelectorAll('.frame');
    for (var i = 0; i < thumbs.length; i++) {
      thumbs[i].firstChild.style.transform = 'scale(' + (thumbs[i].clientWidth / 1920) + ')';
    }
  }

  document.addEventListener('keydown', function (e) {
    if (e.metaKey || e.ctrlKey || e.altKey) return;
    var k = e.key;
    if (k === 'ArrowRight' || k === 'ArrowDown' || k === ' ' || k === 'PageDown' || k === 'Enter') { go(cur + 1); }
    else if (k === 'ArrowLeft' || k === 'ArrowUp' || k === 'PageUp' || k === 'Backspace') { go(cur - 1); }
    else if (k === 'Home') { go(0); }
    else if (k === 'End') { go(n - 1); }
    else if (k === 'n' || k === 'N') { toggle('notes'); }
    else if (k === 'o' || k === 'O' || k === 'g' || k === 'G') { toggle('overview'); }
    else if (k === 'f' || k === 'F') { fullscreen(); }
    else if (k === 'Escape') { document.body.classList.remove('overview'); }
    else return;
    e.preventDefault();
  });

  document.getElementById('stage').addEventListener('click', function (e) {
    if (e.target.closest('a')) return;
    if (e.clientX < window.innerWidth * 0.3) go(cur - 1); else go(cur + 1);
  });
  var x0 = null;
  document.addEventListener('touchstart', function (e) { x0 = e.touches[0].clientX; }, { passive: true });
  document.addEventListener('touchend', function (e) {
    if (x0 === null) return;
    var dx = e.changedTouches[0].clientX - x0; x0 = null;
    if (Math.abs(dx) > 50) go(cur + (dx < 0 ? 1 : -1));
  });

  var hideTimer;
  document.addEventListener('mousemove', function () {
    document.body.classList.add('mouse'); clearTimeout(hideTimer);
    hideTimer = setTimeout(function () { document.body.classList.remove('mouse'); }, 2000);
  });

  document.getElementById('b-prev').onclick = function (e) { e.stopPropagation(); go(cur - 1); };
  document.getElementById('b-next').onclick = function (e) { e.stopPropagation(); go(cur + 1); };
  document.getElementById('b-notes').onclick = function () { toggle('notes'); };
  document.getElementById('b-over').onclick = function () { toggle('overview'); };
  document.getElementById('b-full').onclick = fullscreen;

  window.addEventListener('resize', function () { fit(); scaleThumbs(); });
  window.addEventListener('hashchange', function () { go(fromHash(), true); });
  if (/[?&]notes\\b/.test(location.search)) document.body.classList.add('notes');
  fit();
  go(fromHash(), true);
})();
</script>
</body>
</html>
"""


def main():
    meta = json.loads((DECK / "deck.json").read_text())
    slides = []
    for sid in meta["order"]:
        path = DECK / "slides" / f"{sid}.html"
        slides.append(path.read_text().strip())
    fonts = "\n".join(
        f'<link rel="stylesheet" href="{html.escape(f["href"])}">' for f in meta.get("faces", {}).values()
    )
    page = (
        TEMPLATE.replace("__TITLE__", html.escape(meta["title"]))
        .replace("__FONTS__", '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>\n' + fonts)
        .replace("__SLIDES__", "\n".join(slides))
    )
    OUT.mkdir(exist_ok=True)
    (OUT / "index.html").write_text(page)
    (OUT / ".nojekyll").write_text("")
    print(f"wrote {OUT / 'index.html'} ({len(slides)} slides)")


if __name__ == "__main__":
    main()
