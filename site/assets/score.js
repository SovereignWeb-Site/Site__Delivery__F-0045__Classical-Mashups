// F-0045 score viewer: reads an ACE Music ABC score, draws its section map (bars per section), renders the
// sheet music with bar numbers (abcjs), plays it in the browser and offers its MIDI for download.
// No cookies, no tracking. Playback loads instrument samples from the abcjs default sound font.
(function () {
  'use strict';
  var COLOURS = ['#2f6b4f', '#b5651d', '#3d5a99', '#8e3b5f', '#6b7d2a', '#5b4a8a', '#a33b3b', '#2a7d7d'];

  // Count bars per section from the instrumental voice (Ins), or the first voice when there is none.
  function sections(abc) {
    var out = [], cur = null, voice = null, hasIns = /^V:\s*Ins/m.test(abc);
    abc.split('\n').forEach(function (line) {
      var m = line.match(/^%\s*(.+)$/);
      if (m) { cur = { name: m[1].trim(), bars: 0 }; out.push(cur); return; }
      m = line.match(/^V:\s*(\S+)/);
      if (m) { voice = m[1]; return; }
      if (/^[A-Z]:/.test(line) || !line.trim()) return;
      if ((hasIns && voice !== 'Ins') || (!hasIns && voice !== 'Vocal')) return;
      if (!cur) { cur = { name: 'start', bars: 0 }; out.push(cur); }
      line.split('|').forEach(function (b) {
        b = b.replace(/"[^"]*"/g, '').trim();
        if (!b) return;
        var z = b.match(/^Z(\d*)$/);
        cur.bars += z ? (parseInt(z[1] || '1', 10)) : 1;
      });
    });
    var n = 1;
    out.forEach(function (s) { s.from = n; s.to = n + s.bars - 1; n += s.bars; });
    return out;
  }

  function tempo(abc) { var m = abc.match(/^Q:\s*1\/4=(\d+)/m); return m ? parseInt(m[1], 10) : 120; }

  function drawMap(el, secs, bpm) {
    var total = secs.reduce(function (a, s) { return a + s.bars; }, 0);
    var bar = document.createElement('div'); bar.className = 'map';
    var list = document.createElement('ol'); list.className = 'maplist';
    secs.forEach(function (s, i) {
      var c = COLOURS[i % COLOURS.length];
      var seg = document.createElement('div');
      seg.className = 'seg'; seg.style.flexGrow = s.bars; seg.style.background = c;
      seg.title = s.name + ': bars ' + s.from + ' to ' + s.to;
      seg.textContent = s.bars > 3 ? s.name : '';
      bar.appendChild(seg);
      var secs0 = Math.round((s.from - 1) * 4 * 60 / bpm), secs1 = Math.round(s.to * 4 * 60 / bpm);
      var li = document.createElement('li');
      li.innerHTML = '<span class="dot" style="background:' + c + '"></span><strong></strong> bars ' + s.from +
        ' to ' + s.to + ' (' + s.bars + ' bars, about ' + mmss(secs0) + ' to ' + mmss(secs1) + ' at the written tempo)';
      li.querySelector('strong').textContent = s.name;
      list.appendChild(li);
    });
    el.appendChild(bar); el.appendChild(list);
    var p = document.createElement('p'); p.className = 'small';
    p.textContent = total + ' bars in all, ' + bpm + ' bpm.';
    el.appendChild(p);
  }

  function mmss(t) { var m = Math.floor(t / 60), s = t % 60; return m + ':' + (s < 10 ? '0' : '') + s; }

  function load(block) {
    var src = block.getAttribute('data-score');
    var mapEl = block.querySelector('.sectionmap'), sheet = block.querySelector('.sheet');
    var audio = block.querySelector('.audio'), midi = block.querySelector('.midi');
    fetch(src).then(function (r) { return r.text(); }).then(function (abc) {
      drawMap(mapEl, sections(abc), tempo(abc));
      var shown = abc.replace(/^(X:.*)$/m, '$1\n%%barnumbers 1');
      var visual = ABCJS.renderAbc(sheet, shown, { responsive: 'resize', add_classes: true })[0];
      if (ABCJS.synth.supportsAudio()) {
        var ctl = new ABCJS.synth.SynthController();
        ctl.load(audio, null, { displayPlay: true, displayProgress: true, displayRestart: true, displayWarp: true });
        ctl.setTune(visual, false);
      } else { audio.textContent = 'This browser cannot play the score.'; }
      var link = ABCJS.synth.getMidiFile(abc, { midiOutputType: 'link', fileName: src.split('/').pop().replace('.abc', '') });
      midi.innerHTML = link;
    }).catch(function () { mapEl.textContent = 'The score could not be loaded.'; });
  }

  document.querySelectorAll('[data-score]').forEach(load);
})();
