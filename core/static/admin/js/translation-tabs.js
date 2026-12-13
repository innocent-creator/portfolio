/* Champs traduits (django-modeltranslation) : onglets FR / EN, aux couleurs de Jazzmin.
   Chaque champ « titre_fr » + « titre_en » devient un seul champ « Titre » avec deux onglets.
   Un sélecteur en haut du formulaire bascule tous les champs d'un coup. Anglais vide :
   pastille sur l'onglet, et le texte français en indication (c'est lui qui s'affiche sur le site). */
(function () {
  'use strict';
  const LANGS = ['fr', 'en'];
  const groups = [];

  const fieldOf = (row, lang) => row.querySelector(`.mt[id$="_${lang}"]`);

  const isEmpty = (input) => !input || !input.value.trim();

  function build() {
    document.querySelectorAll('.form-group').forEach((frRow) => {
      const fr = frRow.querySelector('.mt.mt-default');
      if (!fr) return;
      const base = fr.name.replace(/_fr$/, '');
      const enRow = frRow.parentElement.querySelector(`:scope > .form-group.field-${base}_en`);
      const en = enRow && fieldOf(enRow, 'en');
      if (!en) return;

      // Libellé sans « [fr] » et onglets à sa suite.
      const label = frRow.querySelector('label');
      label.childNodes.forEach((n) => { if (n.nodeType === 3) n.textContent = n.textContent.replace(/\s*\[fr\]\s*/i, ' '); });
      const tabs = document.createElement('span');
      tabs.className = 'mt-tabs btn-group btn-group-sm';
      tabs.setAttribute('role', 'group');
      tabs.setAttribute('aria-label', 'Langue du champ');
      const buttons = {};
      LANGS.forEach((lang) => {
        const b = document.createElement('button');
        b.type = 'button';
        b.className = 'btn btn-outline-primary mt-tab';
        b.textContent = lang.toUpperCase();
        b.addEventListener('click', () => show(group, lang, true));
        tabs.appendChild(b);
        buttons[lang] = b;
      });
      label.appendChild(tabs);

      // Le champ anglais prend la place du français, sous le même libellé.
      const enCell = en.closest('[class*="col-"]') || en.parentElement;
      const frCell = fr.closest('[class*="col-"]') || fr.parentElement;
      enCell.classList.add('mt-cell', 'mt-cell--en');
      frCell.classList.add('mt-cell', 'mt-cell--fr');
      frCell.after(enCell);
      enRow.hidden = true;
      if (!en.placeholder && fr.value.trim()) en.placeholder = `Vide = « ${fr.value.trim().slice(0, 120)} » (version française)`;

      const group = { fr, en, frCell, enCell, buttons };
      en.addEventListener('input', () => mark(group));
      groups.push(group);
      // Erreur sur l'anglais : on l'ouvre directement.
      const hasError = enRow.querySelector('.errorlist, .text-red li') || enCell.querySelector('.errorlist');
      show(group, hasError ? 'en' : 'fr', false);
      mark(group);
    });
  }

  function mark(group) {
    const empty = isEmpty(group.en);
    group.buttons.en.classList.toggle('mt-tab--empty', empty);
    group.buttons.en.title = empty ? 'Anglais vide : le site affiche la version française' : 'Version anglaise';
  }

  function show(group, lang, focus) {
    group.frCell.hidden = lang !== 'fr';
    group.enCell.hidden = lang !== 'en';
    LANGS.forEach((l) => {
      group.buttons[l].classList.toggle('active', l === lang);
      group.buttons[l].setAttribute('aria-pressed', String(l === lang));
    });
    if (focus) (lang === 'fr' ? group.fr : group.en).focus();
  }

  function toolbar() {
    if (!groups.length) return;
    const form = document.querySelector('#content-main form, form[id$="_form"]');
    if (!form) return;
    const bar = document.createElement('div');
    bar.className = 'mt-toolbar';
    const missing = groups.filter((g) => !isEmpty(g.fr) && isEmpty(g.en)).length;
    bar.innerHTML = '<span class="mt-toolbar__label">Langue des champs :</span>'
      + '<span class="btn-group btn-group-sm" role="group" aria-label="Langue de tous les champs">'
      + '<button type="button" class="btn btn-primary" data-lang="fr">Français</button>'
      + '<button type="button" class="btn btn-outline-primary" data-lang="en">English</button></span>'
      + (missing ? `<span class="mt-toolbar__hint">${missing} champ${missing > 1 ? 's' : ''} sans anglais (la version française s’affiche)</span>` : '');
    bar.querySelectorAll('button').forEach((b) => b.addEventListener('click', () => {
      groups.forEach((g) => show(g, b.dataset.lang, false));
      bar.querySelectorAll('button').forEach((o) => { o.className = `btn ${o === b ? 'btn-primary' : 'btn-outline-primary'}`; });
    }));
    form.prepend(bar);
  }

  document.addEventListener('DOMContentLoaded', () => { build(); toolbar(); });
})();
