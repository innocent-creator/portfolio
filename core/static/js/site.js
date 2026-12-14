/* Site public : menu mobile, apparition au scroll, envoi du formulaire sans rechargement.
   Tout fonctionne aussi sans JS (le formulaire est un POST classique). */
(() => {
  'use strict';

  /* ---------- Menu mobile ---------- */
  const header = document.querySelector('.site-header');
  const toggle = document.querySelector('.nav-toggle');
  const menu = document.getElementById('site-menu');

  const setMenu = (open) => {
    toggle.setAttribute('aria-expanded', String(open));
    menu.classList.toggle('is-open', open);
  };

  if (toggle && menu) {
    toggle.addEventListener('click', () => setMenu(toggle.getAttribute('aria-expanded') !== 'true'));
    menu.addEventListener('click', (e) => { if (e.target.closest('a')) setMenu(false); });
    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape' && toggle.getAttribute('aria-expanded') === 'true') {
        setMenu(false);
        toggle.focus();
      }
    });
    window.matchMedia('(min-width: 961px)').addEventListener('change', (e) => { if (e.matches) setMenu(false); });
  }

  if (header) {
    const onScroll = () => header.classList.toggle('is-scrolled', window.scrollY > 8);
    onScroll();
    window.addEventListener('scroll', onScroll, { passive: true });
  }

  /* ---------- Apparition au scroll ---------- */
  const reveals = document.querySelectorAll('.reveal');
  const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (reduced || !('IntersectionObserver' in window)) {
    reveals.forEach((el) => el.classList.add('is-visible'));
  } else {
    const io = new IntersectionObserver((entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          entry.target.classList.add('is-visible');
          io.unobserve(entry.target);
        }
      });
    }, { rootMargin: '0px 0px -8% 0px' });
    reveals.forEach((el) => io.observe(el));
  }

  /* ---------- Bandeau des technologies ---------- */
  // Chaque groupe doit être au moins aussi large que le bandeau, sinon un vide
  // apparaît pendant la boucle : on ajoute des copies (décoratives) de la liste.
  const marquee = document.querySelector('[data-marquee]');
  if (marquee) {
    const groups = marquee.querySelectorAll('.loop__group');
    const original = [...groups[1].children];
    const BASE = 30; // secondes par copie de la liste
    const fill = () => {
      if (matchMedia('(prefers-reduced-motion: reduce)').matches) return;
      let copies = groups[0].querySelectorAll('[data-copy-start]').length + 1;
      while (groups[0].scrollWidth < marquee.clientWidth && copies < 12) {
        groups.forEach((group) => {
          original.forEach((item, i) => {
            const clone = item.cloneNode(true);
            clone.setAttribute('aria-hidden', 'true');
            clone.classList.add('is-repeat'); // masqué si mouvement réduit
            if (i === 0) clone.setAttribute('data-copy-start', '');
            group.appendChild(clone);
          });
        });
        copies += 1;
      }
      marquee.style.setProperty('--loop-duration', `${BASE * copies}s`);
    };
    requestAnimationFrame(fill); // après la première mise en page, sans la forcer
    window.addEventListener('load', fill);
    window.addEventListener('resize', fill, { passive: true });
  }

  /* ---------- Carrousel des projets ---------- */
  const loop = document.querySelector('[data-project-loop]');
  if (loop) {
    const track = loop.querySelector('.loop__track');
    const SPEED = 40; // px par seconde
    const setDuration = () => {
      const distance = track.scrollWidth / 2; // un groupe = la moitié de la piste
      if (distance) loop.style.setProperty('--loop-duration', `${(distance / SPEED).toFixed(1)}s`);
    };
    // Section sous la ligne de flottaison : la durée est calculée au chargement complet.
    window.addEventListener('load', setDuration);
    window.addEventListener('resize', setDuration, { passive: true });

    // Pause pendant le toucher (mobile).
    const touchOn = () => loop.classList.add('is-touching');
    const touchOff = () => loop.classList.remove('is-touching');
    loop.addEventListener('touchstart', touchOn, { passive: true });
    loop.addEventListener('touchend', touchOff);
    loop.addEventListener('touchcancel', touchOff);

    // Focus clavier : la piste peut avoir glissé à gauche, hors d'atteinte du
    // défilement. On la fige à 0 (classe is-keyboard) et on centre le lien ciblé ;
    // l'animation reprend quand le focus quitte la rangée.
    loop.addEventListener('focusin', (e) => {
      loop.classList.add('is-keyboard');
      e.target.scrollIntoView({ block: 'nearest', inline: 'center' });
    });
    loop.addEventListener('focusout', (e) => {
      if (loop.contains(e.relatedTarget)) return;
      loop.classList.remove('is-keyboard');
      loop.scrollLeft = 0;
    });
  }

  /* ---------- Formulaire de contact ---------- */
  const form = document.querySelector('[data-contact-form]');
  if (!form) return;

  /* Sujet pré-rempli par « En discuter » (cartes Services). Sans JS, le lien
     ?service=…#contact recharge la page et le serveur remplit le même champ. */
  const subject = form.querySelector('[data-subject]');
  const subjectInput = form.querySelector('[data-subject-input]');
  const setSubject = (title) => {
    if (!subject || !subjectInput) return;
    subjectInput.value = title;
    subject.querySelector('[data-subject-label]').textContent = title;
    subject.hidden = !title;
  };
  document.querySelectorAll('[data-service]').forEach((link) => {
    link.addEventListener('click', (event) => {
      if (!subject) return;
      event.preventDefault();
      setSubject(link.dataset.service);
      const contact = document.getElementById('contact');
      const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
      contact.scrollIntoView({ behavior: reduce ? 'auto' : 'smooth' });
      history.replaceState(null, '', '#contact');
      form.querySelector('input:not([type="hidden"]), textarea')?.focus({ preventScroll: true });
    });
  });
  form.querySelector('[data-subject-clear]')?.addEventListener('click', () => setSubject(''));

  if (!window.fetch) return;

  const status = form.querySelector('[data-form-status]');
  const button = form.querySelector('button[type="submit"]');
  const buttonLabel = button.textContent;

  const showStatus = (text, kind) => {
    status.innerHTML = '';
    const p = document.createElement('p');
    p.className = `form-status__msg form-status__msg--${kind}`;
    p.textContent = text;
    status.appendChild(p);
    status.classList.add('is-visible');
  };

  const clearErrors = () => {
    form.querySelectorAll('[data-error-for]').forEach((el) => { el.textContent = ''; });
    form.querySelectorAll('.field--error').forEach((el) => el.classList.remove('field--error'));
    form.querySelectorAll('[aria-invalid]').forEach((el) => el.removeAttribute('aria-invalid'));
  };

  form.addEventListener('submit', async (event) => {
    event.preventDefault();
    clearErrors();
    button.disabled = true;
    button.textContent = button.dataset.labelSending || buttonLabel;

    try {
      const response = await fetch(form.action, {
        method: 'POST',
        body: new FormData(form),
        headers: { Accept: 'application/json' },
        credentials: 'same-origin',
      });
      const data = await response.json();

      if (data.success) {
        form.reset();
        setSubject('');
        showStatus(data.message, 'success');
      } else {
        showStatus(data.error, 'error');
        let first = null;
        Object.entries(data.errors || {}).forEach(([name, messages]) => {
          const input = form.elements[name];
          const slot = form.querySelector(`[data-error-for="${name}"]`);
          if (slot) slot.textContent = messages.join(' ');
          if (input && input.closest) {
            input.closest('.field')?.classList.add('field--error');
            input.setAttribute('aria-invalid', 'true');
            first = first || input;
          }
        });
        first?.focus();
      }
    } catch {
      form.submit(); // repli : envoi classique
      return;
    } finally {
      button.disabled = false;
      button.textContent = buttonLabel;
    }
  });

  /* Sélecteur de langue : même page, même ancre (#services…) dans l'autre langue. */
  document.querySelectorAll('[data-lang-link]').forEach((link) => {
    link.addEventListener('click', () => {
      if (location.hash) link.hash = location.hash;
    });
  });
})();
