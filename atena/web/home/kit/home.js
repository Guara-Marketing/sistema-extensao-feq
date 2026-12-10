// Home da Extensão FEQ: movimento portado do portal do PET EQ (src/motion/*.ts), em JS puro.
// Sem JS a página funciona inteira (lente estática, carrossel vira lista com scroll-snap).
(() => {
  const reduce = matchMedia('(prefers-reduced-motion: reduce)');
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => [...r.querySelectorAll(s)];

  // ---------- cabeçalho: claro sobre o hero escuro, sólido depois; barra de progresso ----------
  const header = $('[data-header]');
  const hero = $('[data-hero]');
  const onScroll = () => {
    const past = hero ? hero.getBoundingClientRect().bottom < 80 : true;
    header.classList.toggle('on-dark', !past);
    header.classList.toggle('is-solid', past);
    const max = document.documentElement.scrollHeight - innerHeight;
    header.style.setProperty('--p', max > 0 ? (scrollY / max).toFixed(4) : 0);
  };
  addEventListener('scroll', onScroll, { passive: true });
  onScroll();

  // ---------- menu (celular) ----------
  const menu = $('[data-menu]');
  const openBtn = $('[data-menu-open]');
  openBtn?.addEventListener('click', () => { menu.showModal(); openBtn.setAttribute('aria-expanded', 'true'); });
  const fechar = () => { menu.close(); openBtn.setAttribute('aria-expanded', 'false'); };
  $('[data-menu-close]')?.addEventListener('click', fechar);
  $$('a', menu).forEach((a) => a.addEventListener('click', fechar));

  // ---------- hero: lente que revela a foto do curso; frase que alterna ----------
  if (hero) {
    const xray = $('[data-xray]', hero);
    const ring = $('[data-lens]', hero);
    const pauseBtn = $('[data-pause]', hero);
    const phrases = $$('[data-phrase]', hero);
    const photos = $$('[data-photo]', hero);
    const chips = $$('[data-chip]', hero);
    let paused = false, inView = true, w = 0, h = 0, r = 170, mode = 'wander', clock = 0, raf = 0, last = 0;
    const pos = { x: 0, y: 0 }, target = { x: 0, y: 0 };
    const running = () => !paused && inView && !document.hidden && !reduce.matches;
    const wanderAt = (t) => ({
      x: w * (w < 720 ? 0.5 : 0.72) + w * 0.14 * Math.sin(t * 0.00021),
      y: h * (w < 720 ? 0.3 : 0.48) + h * 0.18 * Math.sin(t * 0.00029 + 1.3),
    });
    const apply = () => {
      xray.style.clipPath = `circle(${r}px at ${pos.x}px ${pos.y}px)`;
      ring.style.transform = `translate3d(${pos.x - r}px, ${pos.y - r}px, 0)`;
    };
    const frame = (t) => {
      raf = 0;
      const dt = Math.min(t - last, 50);
      last = t;
      if (running()) { clock += dt; if (mode === 'wander') Object.assign(target, wanderAt(clock)); }
      const k = reduce.matches ? 1 : 1 - Math.pow(1 - 0.12, dt / 16.7);
      pos.x += (target.x - pos.x) * k;
      pos.y += (target.y - pos.y) * k;
      apply();
      if (running() || Math.abs(target.x - pos.x) + Math.abs(target.y - pos.y) > 0.5) kick();
    };
    function kick() { if (raf) return; if (!last) last = performance.now(); raf = requestAnimationFrame(frame); }
    const layout = () => {
      w = hero.clientWidth; h = hero.clientHeight;
      r = Math.max(110, Math.min(200, Math.min(w, h) * 0.21));
      ring.style.width = ring.style.height = `${r * 2}px`;
      if (mode === 'wander') { Object.assign(target, wanderAt(clock)); Object.assign(pos, target); }
      apply(); kick();
    };
    const local = (e) => { const b = hero.getBoundingClientRect(); return { x: e.clientX - b.left, y: e.clientY - b.top }; };
    let idle = 0, lastPointer = 'mouse';
    hero.addEventListener('pointermove', (e) => {
      if (e.pointerType === 'touch' || mode === 'locked') return;
      mode = 'follow'; Object.assign(target, local(e)); clearTimeout(idle); kick();
    });
    hero.addEventListener('pointerleave', (e) => {
      if (e.pointerType === 'touch' || mode === 'locked') return;
      idle = setTimeout(() => { mode = 'wander'; kick(); }, 900);
    });
    hero.addEventListener('pointerdown', (e) => (lastPointer = e.pointerType));
    hero.addEventListener('click', (e) => {
      if (lastPointer !== 'touch' || e.target.closest('a, button')) return;
      if (mode === 'locked') mode = 'wander'; else { mode = 'locked'; Object.assign(target, local(e)); }
      hero.classList.toggle('is-locked', mode === 'locked'); kick();
    });
    pauseBtn?.addEventListener('click', () => {
      paused = !paused;
      pauseBtn.setAttribute('aria-pressed', String(paused));
      hero.classList.toggle('is-paused', paused);
      kick();
    });
    // a frase, a foto sob a lente e o atalho do curso trocam juntos
    let idx = 0;
    if (phrases.length > 1) setInterval(() => {
      if (!running()) return;
      const out = phrases[idx];
      idx = (idx + 1) % phrases.length;
      out.classList.replace('is-on', 'is-out');
      phrases[idx].classList.remove('is-out');
      phrases[idx].classList.add('is-on');
      photos.forEach((p, i) => p.classList.toggle('is-on', i === idx));
      chips.forEach((c, i) => { c.classList.toggle('is-on', i === idx); c.tabIndex = i === idx ? 0 : -1; });
    }, 3600);
    chips.forEach((c, i) => (c.tabIndex = i === 0 ? 0 : -1));
    new IntersectionObserver(([en]) => { inView = !!en?.isIntersecting; kick(); }).observe(hero);
    document.addEventListener('visibilitychange', kick);
    new ResizeObserver(layout).observe(hero);
  }

  // ---------- contadores: sobem até o número que o HTML já traz ----------
  if (!reduce.matches) {
    const io = new IntersectionObserver((ens) => ens.forEach((en) => {
      if (!en.isIntersecting) return;
      io.unobserve(en.target);
      const el = en.target, to = Number(el.dataset.count), suf = el.dataset.suffix || '', t0 = performance.now();
      const tick = (t) => {
        const p = Math.min((t - t0) / 1400, 1);
        el.textContent = `${Math.round(to * (1 - Math.pow(1 - p, 3)))}${suf}`;
        if (p < 1) requestAnimationFrame(tick);
      };
      requestAnimationFrame(tick);
    }));
    $$('[data-count]').forEach((el) => io.observe(el));
  }

  // ---------- revelação dos cabeçalhos ----------
  const rv = new IntersectionObserver((ens) => ens.forEach((en) => en.isIntersecting && (en.target.classList.add('is-in'), rv.unobserve(en.target))), { rootMargin: '0px 0px -12% 0px' });
  $$('.reveal').forEach((el) => { [...el.children].forEach((c, i) => c.style.setProperty('--n', i)); rv.observe(el); });

  // ---------- carrossel de cursos (coverflow) ----------
  const root = $('[data-coverflow]');
  const track = root && $('[data-cf-track]', root);
  if (track) {
    const slides = $$('[data-cf-slide]', track);
    const dots = $('[data-cf-dots]', root), counter = $('[data-cf-counter]', root), live = $('[data-cf-live]', root);
    const pauseBtn = $('[data-cf-pause]', root);
    let visible = slides, index = 0, userPaused = false, hovered = false, focused = false, inView = false;
    const circ = (i, a, n) => { let o = (i - a) % n; if (o > n / 2) o -= n; if (o <= -n / 2) o += n; return o; };
    const render = (announce) => {
      const n = visible.length;
      slides.forEach((s) => {
        s.hidden = !visible.includes(s);
        if (s.hidden) { s.removeAttribute('data-active'); s.removeAttribute('data-near'); }
      });
      visible.forEach((s, i) => {
        const off = circ(i, index, n), active = off === 0;
        s.style.setProperty('--off', off);
        s.toggleAttribute('data-active', active);
        s.toggleAttribute('data-near', Math.abs(off) <= 1);
        s.setAttribute('aria-hidden', String(!active));
        $$('a', s).forEach((a) => (active ? a.removeAttribute('tabindex') : a.setAttribute('tabindex', '-1')));
      });
      $$('button', dots).forEach((d, i) => d.setAttribute('aria-current', String(i === index)));
      counter.textContent = n ? `${String(index + 1).padStart(2, '0')} / ${String(n).padStart(2, '0')}` : '';
      if (announce && n) live.textContent = `Curso ${index + 1} de ${n}: ${visible[index].dataset.name}`;
    };
    const buildDots = () => dots.replaceChildren(...visible.map((s, i) => {
      const b = document.createElement('button');
      b.type = 'button';
      b.setAttribute('aria-label', `Ir para ${s.dataset.name}`);
      b.addEventListener('click', () => goTo(i, true));
      return b;
    }));
    const goTo = (i, announce) => { const n = visible.length; if (!n) return; index = ((i % n) + n) % n; render(announce); };
    $('[data-cf-prev]', root).addEventListener('click', () => goTo(index - 1, true));
    $('[data-cf-next]', root).addEventListener('click', () => goTo(index + 1, true));
    root.addEventListener('keydown', (e) => { if (e.key === 'ArrowLeft') goTo(index - 1, true); else if (e.key === 'ArrowRight') goTo(index + 1, true); });
    track.addEventListener('click', (e) => {
      const s = e.target.closest('[data-cf-slide]');
      if (!s || s.hasAttribute('data-active')) return;
      e.preventDefault(); goTo(visible.indexOf(s), true);
    });
    let startX = 0, lastX = 0, lastT = 0, vel = 0, dragging = false, moved = false;
    track.addEventListener('pointerdown', (e) => { if (e.button !== 0) return; dragging = true; moved = false; startX = lastX = e.clientX; lastT = e.timeStamp; vel = 0; });
    track.addEventListener('pointermove', (e) => {
      if (!dragging) return;
      const dx = e.clientX - startX;
      if (!moved && Math.abs(dx) > 6) { moved = true; track.classList.add('is-dragging'); track.setPointerCapture(e.pointerId); }
      if (!moved) return;
      const dt = Math.max(e.timeStamp - lastT, 1);
      vel = 0.8 * ((e.clientX - lastX) / dt) + 0.2 * vel; lastX = e.clientX; lastT = e.timeStamp;
      track.style.setProperty('--drag', `${dx}px`);
    });
    const endDrag = () => {
      if (!dragging) return;
      dragging = false; track.classList.remove('is-dragging'); track.style.removeProperty('--drag');
      if (!moved) return;
      const width = visible[index]?.offsetWidth || 400;
      const steps = Math.max(-3, Math.min(3, -Math.round((lastX - startX + vel * 180) / (width * 0.6))));
      goTo(index + steps, true);
    };
    track.addEventListener('pointerup', endDrag);
    track.addEventListener('pointercancel', endDrag);
    track.addEventListener('click', (e) => moved && (e.preventDefault(), e.stopImmediatePropagation(), (moved = false)), true);
    const running = () => !userPaused && !hovered && !focused && inView && !document.hidden && !reduce.matches;
    setInterval(() => running() && visible.length > 1 && goTo(index + 1), 6000);
    root.addEventListener('pointerenter', () => (hovered = true));
    root.addEventListener('pointerleave', () => (hovered = false));
    root.addEventListener('focusin', () => (focused = true));
    root.addEventListener('focusout', (e) => (focused = root.contains(e.relatedTarget)));
    new IntersectionObserver(([en]) => (inView = !!en?.isIntersecting), { threshold: 0.3 }).observe(root);
    pauseBtn.addEventListener('click', () => {
      userPaused = !userPaused;
      pauseBtn.setAttribute('aria-pressed', String(userPaused));
      pauseBtn.setAttribute('aria-label', userPaused ? 'Retomar rotação automática' : 'Pausar rotação automática');
    });
    const chips = $$('[data-filter]');
    chips.forEach((chip) => chip.addEventListener('click', () => {
      chips.forEach((c) => c.setAttribute('aria-pressed', String(c === chip)));
      const f = chip.dataset.filter, cur = visible[index];
      visible = slides.filter((s) => f === 'todos' || (s.dataset.grupos || '').split(' ').includes(f));
      index = cur && visible.includes(cur) ? visible.indexOf(cur) : 0;
      buildDots(); render();
      live.textContent = `${visible.length} cursos: ${chip.textContent.trim()}`;
    }));
    buildDots(); render();
  }

  // ---------- manifesto: as linhas acendem com a rolagem (só em telas largas) ----------
  const man = $('[data-manifesto]');
  if (man) {
    const lines = $$('.line', man);
    const set = (el, t) => { el.style.setProperty('--lp', t.toFixed(3)); el.classList.toggle('is-lit', t > 0.95); };
    if (!reduce.matches && matchMedia('(min-width: 900px)').matches) {
      man.classList.add('is-scrub');
      let ticking = false;
      const upd = () => {
        ticking = false;
        const b = man.getBoundingClientRect(), vh = innerHeight, s = vh * 0.85, e = vh * 0.4 - b.height;
        const p = Math.min(Math.max((s - b.top) / (s - e), 0), 1);
        lines.forEach((el, i) => set(el, Math.min(Math.max(p * lines.length - i, 0), 1)));
      };
      addEventListener('scroll', () => { if (!ticking) { ticking = true; requestAnimationFrame(upd); } }, { passive: true });
      upd();
    }
  }

  // ---------- depoimentos: pausar as fileiras ----------
  const mq = $('[data-marquees]'), mqBtn = mq && $('[data-marquee-pause]', mq);
  mqBtn?.addEventListener('click', () => {
    const p = mq.classList.toggle('is-paused');
    mqBtn.setAttribute('aria-pressed', String(p));
    mqBtn.setAttribute('aria-label', p ? 'Retomar depoimentos em movimento' : 'Pausar depoimentos em movimento');
  });
})();
