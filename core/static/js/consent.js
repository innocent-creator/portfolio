/* Consentement aux cookies — bandeau, panneau « Personnaliser », activation des scripts.
   Gabarit : core/templates/core/partials/consent.html. Aucune bibliothèque externe.

   - Bandeau affiché seulement si au moins une catégorie non essentielle est déclarée
     (data-consent-categories) et qu'aucun choix valide n'est mémorisé.
   - Choix mémorisé 6 mois dans le stockage local (« cookie-consent »), puis redemandé ;
     redemandé aussi si la liste des catégories change.
   - Scripts optionnels : <script type="text/plain" data-consent="analytics" data-src="…">,
     jamais exécutés avant accord ; recréés en vrais scripts après « Tout accepter » ou un
     choix enregistré. Retirer un accord recharge la page : ils ne tournent plus.
   - Panneau : role="dialog", focus piégé, Échap = tout refuser. */
(() => {
  const root = document.querySelector('[data-consent]');
  if (!root) return;

  const KEY = 'cookie-consent';
  const categories = (root.dataset.consentCategories || '').split(',').filter(Boolean);
  const maxAge = Number(root.dataset.consentMaxAge || 182) * 24 * 3600 * 1000;
  const banner = root.querySelector('[data-consent-banner]');
  const panel = root.querySelector('[data-consent-panel]');
  const dialog = root.querySelector('[data-consent-dialog]');
  let memory = null; // si le stockage local est indisponible (navigation privée stricte)
  let returnFocus = null;

  const all = (value) => Object.fromEntries(categories.map((c) => [c, value]));

  function read() {
    let stored = memory;
    try { stored = JSON.parse(localStorage.getItem(KEY)) || memory; } catch (e) { /* stockage bloqué */ }
    if (!stored || stored.v !== 1 || Date.now() - stored.ts > maxAge || stored.cats !== categories.join(',')) return null;
    return stored.choices || {};
  }

  function activate(choices) {
    document.querySelectorAll('script[type="text/plain"][data-consent]').forEach((inert) => {
      if (!choices[inert.dataset.consent] || inert.dataset.consentActive) return;
      const script = document.createElement('script');
      for (const { name, value } of Array.from(inert.attributes)) {
        if (!['type', 'data-consent', 'data-src', 'nonce'].includes(name)) script.setAttribute(name, value);
      }
      if (inert.nonce) script.nonce = inert.nonce;
      if (inert.dataset.src) script.src = inert.dataset.src;
      else script.textContent = inert.textContent;
      inert.dataset.consentActive = '1';
      inert.after(script);
    });
  }

  function save(choices) {
    const previous = read() || {};
    const record = { v: 1, ts: Date.now(), cats: categories.join(','), choices };
    memory = record;
    try { localStorage.setItem(KEY, JSON.stringify(record)); } catch (e) { /* mémoire seulement */ }
    document.dispatchEvent(new CustomEvent('consent:change', { detail: choices }));
    // Accord retiré pour un script déjà lancé : on recharge pour qu'il ne tourne plus.
    if (categories.some((c) => previous[c] && !choices[c])) { window.location.reload(); return; }
    activate(choices);
  }

  /* ── Panneau ──────────────────────────────────────────────────── */
  const focusables = () => Array.from(dialog.querySelectorAll(
    'a[href], button:not([disabled]), input:not([disabled]), [tabindex]:not([tabindex="-1"])'));

  function openPanel() {
    const current = read() || {};
    dialog.querySelectorAll('[data-consent-category]').forEach((box) => {
      box.checked = Boolean(current[box.dataset.consentCategory]);
    });
    returnFocus = document.activeElement;
    panel.hidden = false;
    document.documentElement.classList.add('consent-open');
    dialog.focus();
  }

  function closePanel() {
    if (panel.hidden) return;
    panel.hidden = true;
    document.documentElement.classList.remove('consent-open');
    if (returnFocus && document.contains(returnFocus) && !banner.contains(returnFocus)) returnFocus.focus();
  }

  function decide(choices) {
    banner.hidden = true;
    closePanel();
    if (categories.length) save(choices);
  }

  dialog.addEventListener('keydown', (event) => {
    if (event.key === 'Escape') { event.preventDefault(); decide(all(false)); return; }
    if (event.key !== 'Tab') return;
    const items = focusables();
    if (!items.length) { event.preventDefault(); return; }
    const first = items[0];
    const last = items[items.length - 1];
    if (event.shiftKey && (document.activeElement === first || document.activeElement === dialog)) {
      event.preventDefault(); last.focus();
    } else if (!event.shiftKey && document.activeElement === last) {
      event.preventDefault(); first.focus();
    }
  });

  banner.addEventListener('keydown', (event) => {
    if (event.key === 'Escape') { event.preventDefault(); decide(all(false)); }
  });

  root.addEventListener('click', (event) => {
    const button = event.target.closest('button');
    if (!button) return;
    if (button.matches('[data-consent-accept]')) decide(all(true));
    else if (button.matches('[data-consent-reject]')) decide(all(false));
    else if (button.matches('[data-consent-customize]')) openPanel();
    else if (button.matches('[data-consent-close]')) closePanel();
    else if (button.matches('[data-consent-save]')) {
      const choices = all(false);
      dialog.querySelectorAll('[data-consent-category]').forEach((box) => { choices[box.dataset.consentCategory] = box.checked; });
      decide(choices);
    }
  });

  // « Gérer les cookies » (pied de page) : rouvre le panneau à tout moment.
  document.addEventListener('click', (event) => {
    if (event.target.closest('[data-consent-open]')) { event.preventDefault(); openPanel(); }
  });

  /* ── Au chargement ────────────────────────────────────────────── */
  const stored = read();
  if (stored) activate(stored);
  else if (categories.length) banner.hidden = false;
})();
