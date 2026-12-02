(() => {
  const d = document.documentElement;
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const reduce = matchMedia('(prefers-reduced-motion: reduce)');
  const EASE = 'cubic-bezier(.32,.72,0,1)';
  const isDesk = () => matchMedia('(min-width:1100px)').matches;
  const isPhone = () => matchMedia('(max-width:640px)').matches;
  const save = (k, v) => { try { localStorage.setItem(k, v); } catch (e) {} };

  /* ---------- language segmented control with stretching pill ---------- */
  const seg = $('#langSeg'), pill = seg && $('.pill', seg);
  function place(btn, animate) {
    const r = btn.getBoundingClientRect(), p = seg.getBoundingClientRect();
    const x = r.left - p.left, w = r.width;
    const prev = pill._s;
    pill.style.width = '1px';
    pill.style.transformOrigin = '0 50%';
    const to = `translateX(${x}px) scaleX(${w})`;
    if (animate && prev && !reduce.matches) {
      const goingRight = x > prev.x;
      const minX = Math.min(prev.x, x), maxR = Math.max(prev.x + prev.w, x + w);
      const mid = `translateX(${minX}px) scaleX(${maxR - minX}) scaleY(.85)`;
      // leading edge first, trailing follows
      pill.animate([
        { transform: `translateX(${prev.x}px) scaleX(${prev.w})` },
        { transform: mid, offset: .45 },
        { transform: to }
      ], { duration: 420, easing: EASE });
      void goingRight;
    }
    pill.style.transform = to;
    pill._s = { x, w };
  }
  function setLang(v, animate) {
    d.dataset.lang = v; save('dnsbook-lang', v);
    $$('button', seg).forEach(b => b.setAttribute('aria-checked', String(b.dataset.v === v)));
    place($(`button[data-v="${v}"]`, seg), animate);
  }
  if (seg) {
    setLang(d.dataset.lang || 'bi', false);
    $$('button', seg).forEach(b => b.addEventListener('click', () => {
      // keep reading position anchored to the paragraph at top of viewport
      const anchor = $$('.unit, .doc h2, .doc h3, .doc h4').find(el => el.getBoundingClientRect().bottom > 72);
      const before = anchor && anchor.getBoundingClientRect().top;
      setLang(b.dataset.v, true);
      if (anchor) window.scrollBy(0, anchor.getBoundingClientRect().top - before);
    }));
    seg.addEventListener('keydown', e => {
      if (!['ArrowLeft', 'ArrowRight'].includes(e.key)) return;
      const bs = $$('button', seg), i = bs.findIndex(b => b.dataset.v === d.dataset.lang);
      const n = bs[(i + (e.key === 'ArrowRight' ? 1 : bs.length - 1)) % bs.length];
      n.click(); n.focus();
    });
    addEventListener('resize', () => place($(`button[data-v="${d.dataset.lang}"]`, seg), false));
    document.fonts && document.fonts.ready.then(() => place($(`button[data-v="${d.dataset.lang}"]`, seg), false));
  }

  /* ---------- theme ---------- */
  $('#themeBtn')?.addEventListener('click', () => {
    const t = d.dataset.theme === 'dark' ? 'light' : 'dark';
    d.dataset.theme = t; save('dnsbook-theme', t);
  });

  /* ---------- table of contents drawer ---------- */
  const side = $('#side'), btn = $('#tocBtn'), scrim = $('#scrim');
  const items = $$('.toc li', side);
  items.slice(0, 40).forEach((li, i) => li.style.transitionDelay = `${Math.min(i, 20) * 25}ms`);
  let lastFocus = null;
  function openMobile(on) {
    if (on) {
      lastFocus = document.activeElement;
      scrim.hidden = false; requestAnimationFrame(() => scrim.classList.add('on'));
      side.classList.add('open'); btn.setAttribute('aria-expanded', 'true');
      const cur = $('[aria-current=page]', side) || $('a', side);
      setTimeout(() => { cur.focus({ preventScroll: true }); cur.scrollIntoView({ block: 'center' }); }, 60);
    } else {
      scrim.classList.remove('on'); side.classList.remove('open'); btn.setAttribute('aria-expanded', 'false');
      setTimeout(() => { if (!side.classList.contains('open')) scrim.hidden = true; }, 400);
      lastFocus && lastFocus.focus && lastFocus.focus({ preventScroll: true });
    }
  }
  function syncDesk() {
    if (isDesk()) btn.setAttribute('aria-expanded', String(d.dataset.side !== 'closed'));
    else btn.setAttribute('aria-expanded', String(side.classList.contains('open')));
  }
  btn.addEventListener('click', () => {
    if (isDesk()) {
      const closed = d.dataset.side === 'closed';
      if (closed) delete d.dataset.side; else d.dataset.side = 'closed';
      save('dnsbook-side', closed ? 'open' : 'closed'); syncDesk();
    } else openMobile(!side.classList.contains('open'));
  });
  scrim.addEventListener('click', () => openMobile(false));
  addEventListener('keydown', e => {
    if (e.key !== 'Escape') return;
    if (sheet.classList.contains('on')) closeSheet();
    else if (side.classList.contains('open')) openMobile(false);
  });
  addEventListener('resize', syncDesk); syncDesk();
  // swipe the drawer closed (follows finger 1:1)
  let sx = null, dx = 0;
  side.addEventListener('touchstart', e => { if (!isDesk()) { sx = e.touches[0].clientX; dx = 0; side.style.transition = 'none'; } }, { passive: true });
  side.addEventListener('touchmove', e => { if (sx == null) return; dx = Math.min(0, e.touches[0].clientX - sx); side.style.transform = `translateX(${dx}px)`; }, { passive: true });
  side.addEventListener('touchend', () => { if (sx == null) return; side.style.transition = ''; side.style.transform = ''; if (dx < -60) openMobile(false); sx = null; });
  // keep current chapter visible in sidebar
  const cur = $('[aria-current=page]', side);
  if (cur && isDesk()) cur.scrollIntoView({ block: 'center' });

  /* ---------- notes ---------- */
  const sheet = $('#sheet'), sheetIn = $('#sheetIn');
  let sheetFrom = null;
  function openSheet(note, from) {
    sheetFrom = from;
    sheetIn.innerHTML = `<h3>${$('.note-t', note).textContent}</h3>` + $('.note-in', note).innerHTML;
    sheet.hidden = false; scrim.hidden = false;
    requestAnimationFrame(() => { sheet.classList.add('on'); scrim.classList.add('on'); });
    sheetIn.scrollTop = 0; sheet.setAttribute('tabindex', '-1'); setTimeout(() => sheet.focus({ preventScroll: true }), 50);
  }
  function closeSheet() {
    sheet.classList.remove('on'); scrim.classList.remove('on');
    setTimeout(() => { if (!sheet.classList.contains('on')) { sheet.hidden = true; if (!side.classList.contains('open')) scrim.hidden = true; } }, 500);
    sheetFrom && sheetFrom.focus({ preventScroll: true });
  }
  scrim.addEventListener('click', () => { if (sheet.classList.contains('on')) closeSheet(); });
  $$('[data-note]').forEach(n => {
    const h = $('.note-head', n);
    h.addEventListener('click', () => {
      if (isPhone()) return openSheet(n, h);
      const o = n.classList.toggle('open'); h.setAttribute('aria-expanded', String(o));
    });
  });
  // pull sheet down to close, keeps release velocity
  let sy = null, ly = 0, lt = 0, vy = 0, dy = 0;
  sheet.addEventListener('touchstart', e => {
    if (sheetIn.scrollTop > 0 && !e.target.closest('.sheet-grip')) return;
    sy = e.touches[0].clientY; ly = sy; lt = performance.now(); dy = 0; sheet.style.transition = 'none';
  }, { passive: true });
  sheet.addEventListener('touchmove', e => {
    if (sy == null) return; const y = e.touches[0].clientY, t = performance.now();
    dy = Math.max(0, y - sy); vy = (y - ly) / Math.max(1, t - lt); ly = y; lt = t;
    sheet.style.transform = `translateY(${dy}px)`;
  }, { passive: true });
  sheet.addEventListener('touchend', () => {
    if (sy == null) return; sy = null; sheet.style.transition = ''; sheet.style.transform = '';
    if (dy > 120 || vy > .6) closeSheet();
  });

  /* ---------- reveal on scroll ---------- */
  const rv = $$('.reveal');
  if (reduce.matches || !('IntersectionObserver' in window)) rv.forEach(e => e.classList.add('in'));
  else {
    const io = new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting) { e.target.classList.add('in'); io.unobserve(e.target); } }), { rootMargin: '0px 0px -6% 0px' });
    rv.forEach(e => io.observe(e));
  }
  // hash targets: reveal immediately
  if (location.hash) { const t = document.getElementById(decodeURIComponent(location.hash.slice(1))); t && t.closest('.reveal')?.classList.add('in'); }
})();
