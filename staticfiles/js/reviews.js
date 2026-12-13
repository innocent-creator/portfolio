/* Carrousel des avis clients : défilement automatique (5 s), boucle infinie,
   flèches, glisser, clavier, pause (survol, focus, toucher, onglet caché, bouton).
   Sans JavaScript, la rangée reste défilable à la main (scroll-snap). */
(() => {
  const root = document.querySelector('[data-reviews]');
  if (!root) return;

  const viewport = root.querySelector('[data-reviews-viewport]');
  const track = root.querySelector('[data-reviews-track]');
  const controls = root.querySelector('[data-reviews-controls]');
  const prevBtn = root.querySelector('[data-reviews-prev]');
  const nextBtn = root.querySelector('[data-reviews-next]');
  const pauseBtn = root.querySelector('[data-reviews-pause]');
  const seg = root.querySelector('[data-reviews-seg]');
  const fill = root.querySelector('[data-reviews-fill]');
  const originals = [...track.children];
  const n = originals.length;
  const reduceMotion = matchMedia('(prefers-reduced-motion: reduce)');

  let perView = 0;      // cartes entièrement visibles (3 / 2 / 1, lu dans le CSS)
  let active = false;   // carrousel ou grille statique
  let k = 0;            // nombre de clones de chaque côté
  let index = 0;        // position dans la piste, clones compris
  const pauses = new Set();

  const mod = (a, b) => ((a % b) + b) % b;
  const current = () => mod(index - k, n);
  // Mesure au sous-pixel : offsetLeft arrondit, et l'erreur se cumule sur plusieurs cartes.
  const step = () => {
    const items = track.children;
    return items.length > 1 ? items[1].getBoundingClientRect().left - items[0].getBoundingClientRect().left : 0;
  };

  /* ---------- Position ---------- */
  const place = (animate) => {
    track.classList.toggle('is-instant', !animate);
    track.style.transform = `translate3d(${-index * step()}px, 0, 0)`;
    if (!animate) {
      void track.offsetWidth; // applique la position avant de réactiver la transition
      track.classList.remove('is-instant');
    }
  };

  // Hors des originaux (sur un clone) : on se replace sur l'original équivalent, sans animation.
  const normalize = () => {
    if (index >= k + n) { index -= n; place(false); }
    else if (index < k) { index += n; place(false); }
  };

  const updateProgress = () => {
    seg.style.width = `${100 / n}%`;
    seg.style.left = `${(current() * 100) / n}%`;
  };

  const restartTimer = () => {
    fill.classList.remove('is-running');
    void fill.offsetWidth; // relance l'animation de remplissage (= le minuteur de 5 s)
    if (active && !reduceMotion.matches) fill.classList.add('is-running');
  };

  const go = (delta) => {
    if (!active) return;
    normalize();
    index += delta;
    place(true);
    updateProgress();
    restartTimer();
  };

  track.addEventListener('transitionend', (e) => {
    if (e.target === track && e.propertyName === 'transform') normalize();
  });

  // Le minuteur est l'animation CSS de la barre : la mettre en pause conserve le temps restant.
  fill.addEventListener('animationend', () => go(1));

  /* ---------- Pauses ---------- */
  const setPause = (reason, on) => {
    if (on) pauses.add(reason); else pauses.delete(reason);
    root.classList.toggle('is-paused', pauses.size > 0);
  };

  root.addEventListener('mouseenter', () => setPause('hover', true));
  root.addEventListener('mouseleave', () => setPause('hover', false));
  // Pause au focus clavier seulement : un clic de souris sur une flèche ne doit pas figer le carrousel.
  root.addEventListener('focusin', (e) => { if (e.target.matches(':focus-visible')) setPause('focus', true); });
  root.addEventListener('focusout', (e) => { if (!root.contains(e.relatedTarget)) setPause('focus', false); });
  document.addEventListener('visibilitychange', () => setPause('hidden', document.hidden));

  pauseBtn.addEventListener('click', () => {
    const paused = !pauses.has('user');
    setPause('user', paused);
    root.classList.toggle('is-user-paused', paused);
    pauseBtn.setAttribute('aria-label', paused ? pauseBtn.dataset.labelPlay : pauseBtn.dataset.labelPause);
  });

  /* ---------- Flèches et clavier ---------- */
  prevBtn.addEventListener('click', () => go(-1));
  nextBtn.addEventListener('click', () => go(1));
  root.addEventListener('keydown', (e) => {
    if (!active || e.target.closest('input, textarea, select')) return;
    if (e.key === 'ArrowLeft') { e.preventDefault(); go(-1); }
    if (e.key === 'ArrowRight') { e.preventDefault(); go(1); }
  });

  // Tab vers un lien d'une carte hors cadre : on amène cette carte en vue. Le navigateur
  // ferait sinon défiler le cadre lui-même (scrollLeft), ce qui fausserait la position.
  viewport.addEventListener('focusin', (e) => {
    const card = e.target.closest('[data-review]');
    const i = originals.indexOf(card);
    if (!active || i < 0) return;
    viewport.scrollLeft = 0;
    normalize();
    if (current() !== i) { index = k + i; place(true); updateProgress(); restartTimer(); }
  });
  viewport.addEventListener('scroll', () => { viewport.scrollLeft = 0; });

  /* ---------- Glisser (doigt, stylet ou souris) ---------- */
  let drag = null;
  viewport.addEventListener('pointerdown', (e) => {
    if (!active || (e.pointerType === 'mouse' && e.button !== 0)) return;
    normalize();
    drag = { x: e.clientX, dx: 0, base: -index * step(), id: e.pointerId };
    setPause('touch', true);
  });
  viewport.addEventListener('pointermove', (e) => {
    if (!drag || e.pointerId !== drag.id) return;
    drag.dx = e.clientX - drag.x;
    if (Math.abs(drag.dx) > 6 && !track.classList.contains('is-instant')) {
      viewport.setPointerCapture(e.pointerId);
      track.classList.add('is-instant');
    }
    if (track.classList.contains('is-instant')) track.style.transform = `translate3d(${drag.base + drag.dx}px, 0, 0)`;
  });
  const endDrag = () => {
    if (!drag) return;
    const { dx } = drag;
    drag = null;
    track.classList.remove('is-instant');
    setPause('touch', false);
    if (Math.abs(dx) > Math.min(60, step() * 0.2)) go(dx < 0 ? 1 : -1);
    else if (Math.abs(dx) > 6) place(true);
    if (Math.abs(dx) > 6) {
      // un glissement n'est pas un clic sur un lien de la carte
      viewport.addEventListener('click', (ev) => { ev.preventDefault(); ev.stopPropagation(); }, { capture: true, once: true });
    }
  };
  viewport.addEventListener('pointerup', endDrag);
  viewport.addEventListener('pointercancel', endDrag);

  /* ---------- Mise en place : carrousel ou grille ---------- */
  const clone = (el) => {
    const c = el.cloneNode(true);
    c.setAttribute('aria-hidden', 'true');
    c.removeAttribute('role');
    c.removeAttribute('aria-label');
    c.classList.add('is-clone');
    c.querySelectorAll('a, button, [tabindex]').forEach((a) => a.setAttribute('tabindex', '-1'));
    return c;
  };

  const setup = () => {
    const per = parseFloat(getComputedStyle(root).getPropertyValue('--per')) || 1;
    if (per === perView && root.classList.contains('is-ready')) { place(false); return; }
    perView = per;
    const keep = active ? current() : 0; // garde l'avis courant au redimensionnement
    track.querySelectorAll('.is-clone').forEach((c) => c.remove());
    active = n > perView;
    root.classList.toggle('is-active', active);
    root.classList.toggle('is-static', !active);
    controls.hidden = !active;
    root.tabIndex = active ? 0 : -1;
    if (!active) {
      track.style.transform = '';
      fill.classList.remove('is-running');
      root.classList.add('is-ready');
      return;
    }
    k = Math.ceil(perView) + 1;
    for (let i = 0; i < k; i += 1) {
      track.insertBefore(clone(originals[mod(n - 1 - i, n)]), track.firstChild);
      track.appendChild(clone(originals[mod(i, n)]));
    }
    index = k + keep;
    place(false);
    updateProgress();
    restartTimer();
    root.classList.add('is-ready');
  };

  let resizeTimer;
  window.addEventListener('resize', () => {
    clearTimeout(resizeTimer);
    resizeTimer = setTimeout(setup, 120);
  }, { passive: true });
  reduceMotion.addEventListener('change', restartTimer);

  // Section loin sous la ligne de flottaison : mise en place (mesures, clones) seulement
  // à l'approche, pour ne pas forcer une mise en page pendant le chargement.
  if ('IntersectionObserver' in window) {
    const io = new IntersectionObserver((entries) => {
      if (entries.some((e) => e.isIntersecting)) { io.disconnect(); setup(); }
    }, { rootMargin: '400px 0px' });
    io.observe(root);
  } else {
    setup();
  }
})();
