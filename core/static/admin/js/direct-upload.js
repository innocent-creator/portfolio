/* Envoi direct navigateur → Cloudinary pour les champs fichier de l'admin.
 *
 * Le fichier part vers Cloudinary dès sa sélection (barre de progression) ; le formulaire
 * Django ne reçoit ensuite qu'un jeton texte. Plus de limite de 4,5 Mo (Vercel) ni
 * d'enregistrement qui tourne dans le vide. Voir core/direct_upload.py.
 *
 * Garde-fou pour les autres formulaires : un envoi classique de fichiers de plus de 4 Mo
 * est bloqué avant de partir, avec un message clair.
 */
(function () {
  'use strict';

  var SERVER_LIMIT = 4 * 1024 * 1024; // marge sous les 4,5 Mo de Vercel
  var IMAGE_EXT = ['jpg', 'jpeg', 'png', 'webp', 'gif', 'avif', 'heic', 'heif'];
  var pending = 0;

  function $(root, sel) { return root.querySelector(sel); }
  function show(el, on) { if (el) el.hidden = !on; }
  function mo(n) { return (n / 1048576).toFixed(1).replace('.', ',') + ' Mo'; }
  function ext(name) { var m = /\.([a-z0-9]+)$/i.exec(name || ''); return m ? m[1].toLowerCase() : ''; }

  function csrfToken(box) {
    var form = box.closest('form');
    var input = form && form.querySelector('input[name="csrfmiddlewaretoken"]');
    if (input) return input.value;
    var m = document.cookie.match(/(?:^|;\s*)csrftoken=([^;]+)/);
    return m ? decodeURIComponent(m[1]) : '';
  }

  function setError(box, msg) {
    var el = $(box, '[data-du-error]');
    el.textContent = msg || '';
    show(el, !!msg);
  }

  function setStatus(box, pct, text) {
    show($(box, '[data-du-progress]'), pct !== null);
    if (pct !== null) $(box, '[data-du-bar]').style.width = Math.round(pct) + '%';
    $(box, '[data-du-status]').textContent = text || '';
  }

  function busy(box, on) {
    box.classList.toggle('is-busy', on);
    show($(box, '[data-du-cancel]'), on);
    $(box, '[data-du-input]').disabled = on;
    pending += on ? 1 : -1;
  }

  function validate(box, file) {
    var kind = box.dataset.kind;
    var max = parseInt(box.dataset.maxBytes, 10);
    var e = ext(file.name);
    if (kind === 'pdf' && (e !== 'pdf' || (file.type && file.type !== 'application/pdf'))) {
      return 'Le CV doit être un fichier PDF (.pdf).';
    }
    if (kind === 'image' && IMAGE_EXT.indexOf(e) === -1 && !/^image\//.test(file.type || '')) {
      return 'Choisissez une image (JPG, PNG, WebP, GIF, AVIF ou HEIC).';
    }
    if (file.size > max) return 'Fichier trop lourd : ' + mo(file.size) + ', ' + box.dataset.maxMb + ' Mo maximum.';
    if (!file.size) return 'Ce fichier est vide.';
    return '';
  }

  function post(box, url, data) {
    data.append('csrfmiddlewaretoken', csrfToken(box));
    data.append('field', box.dataset.field);
    return fetch(url, { method: 'POST', body: data, credentials: 'same-origin',
                        headers: { 'X-CSRFToken': csrfToken(box) } })
      .catch(function () { throw new Error('Connexion interrompue, réessayez.'); })
      .then(function (r) {
        return r.json().catch(function () { return {}; }).then(function (json) {
          if (!r.ok) {
            throw new Error(json.error || (r.status === 403
              ? 'Session expirée : rechargez la page et reconnectez-vous.'
              : 'Erreur du serveur (' + r.status + '), réessayez.'));
          }
          return json;
        });
      });
  }

  function cloudinaryMessage(xhr) {
    var msg = '';
    try { msg = JSON.parse(xhr.responseText).error.message || ''; } catch (e) { /* réponse illisible */ }
    if (/too large|file size/i.test(msg)) return 'Fichier trop lourd pour Cloudinary.';
    if (/format|invalid image|unsupported/i.test(msg)) return 'Format de fichier non accepté.';
    if (/stale|expired|signature/i.test(msg)) return 'Autorisation expirée : réessayez.';
    return 'Envoi refusé par Cloudinary' + (msg ? ' (' + msg + ')' : '') + '. Réessayez.';
  }

  function sendToCloudinary(box, signed, file) {
    return new Promise(function (resolve, reject) {
      var xhr = new XMLHttpRequest();
      var data = new FormData();
      Object.keys(signed.fields).forEach(function (k) { data.append(k, signed.fields[k]); });
      data.append('file', file);
      box._xhr = xhr;
      xhr.open('POST', signed.url);
      xhr.upload.onprogress = function (ev) {
        if (ev.lengthComputable) {
          setStatus(box, ev.loaded / ev.total * 100,
            'Envoi… ' + Math.round(ev.loaded / ev.total * 100) + ' % (' + mo(ev.loaded) + ' / ' + mo(ev.total) + ')');
        }
      };
      xhr.onload = function () {
        if (xhr.status >= 200 && xhr.status < 300) {
          try { resolve(JSON.parse(xhr.responseText)); } catch (e) { reject(new Error('Réponse de Cloudinary illisible, réessayez.')); }
        } else {
          reject(new Error(cloudinaryMessage(xhr)));
        }
      };
      xhr.onerror = function () { reject(new Error('Connexion interrompue, réessayez.')); };
      xhr.ontimeout = xhr.onerror;
      xhr.onabort = function () { reject(new Error('Envoi annulé.')); };
      xhr.send(data);
    });
  }

  function start(box, file) {
    setError(box, '');
    show($(box, '[data-du-retry]'), false);
    var problem = validate(box, file);
    if (problem) { setError(box, problem); return; }
    box._file = file;
    busy(box, true);
    setStatus(box, 0, 'Préparation…');

    var signData = new FormData();
    signData.append('filename', file.name);
    signData.append('size', String(file.size));
    post(box, box.dataset.signUrl, signData)
      .then(function (signed) { return sendToCloudinary(box, signed, file); })
      .then(function (res) {
        setStatus(box, 100, 'Vérification…');
        var v = new FormData();
        v.append('public_id', res.public_id);
        return post(box, box.dataset.verifyUrl, v);
      })
      .then(function (ok) {
        busy(box, false);
        box._file = null;
        done(box, ok);
      })
      .catch(function (err) {
        busy(box, false);
        setStatus(box, null);
        setError(box, err.message || 'Échec de l’envoi, réessayez.');
        show($(box, '[data-du-retry]'), !!box._file && err.message !== 'Envoi annulé.');
      });
  }

  function done(box, ok) {
    $(box, '[data-du-token]').value = ok.token;
    $(box, '[data-du-clear]').value = '';
    var link = $(box, '[data-du-name]');
    link.textContent = ok.name;
    link.href = ok.url;
    $(box, '[data-du-size]').textContent = ok.size;
    var img = $(box, '[data-du-thumb]');
    if (img) {
      img.src = ok.url.replace('/upload/', '/upload/w_240,h_240,c_limit,f_auto,q_auto/');
      img.hidden = false;
      $(box, '[data-du-link]').href = ok.url;
    }
    show($(box, '[data-du-current]'), true);
    show($(box, '[data-du-empty]'), false);
    show($(box, '[data-du-removed]'), false);
    show($(box, '[data-du-remove]'), !box.hasAttribute('data-required'));
    $(box, '[data-du-pick-label]').textContent = 'Remplacer';
    setStatus(box, 100, 'Fichier envoyé. Cliquez sur « Enregistrer » pour le garder.');
    box.classList.add('is-done');
  }

  document.addEventListener('change', function (ev) {
    var input = ev.target;
    if (!input.matches || !input.matches('[data-du-input]')) return;
    var box = input.closest('[data-du]');
    if (box && input.files && input.files[0]) start(box, input.files[0]);
    input.value = ''; // même fichier re-sélectionnable après une erreur
  });

  document.addEventListener('click', function (ev) {
    var btn = ev.target.closest && ev.target.closest('[data-du-remove],[data-du-undo],[data-du-retry],[data-du-cancel]');
    if (!btn) return;
    var box = btn.closest('[data-du]');
    if (!box) return;
    ev.preventDefault();
    if (btn.hasAttribute('data-du-retry')) {
      if (box._file) start(box, box._file);
    } else if (btn.hasAttribute('data-du-cancel')) {
      if (box._xhr) box._xhr.abort();
    } else if (btn.hasAttribute('data-du-remove')) {
      $(box, '[data-du-token]').value = '';
      $(box, '[data-du-clear]').value = '1';
      show($(box, '[data-du-current]'), false);
      show($(box, '[data-du-removed]'), true);
      show(btn, false);
      setStatus(box, null);
    } else { // annuler la suppression
      $(box, '[data-du-clear]').value = '';
      show($(box, '[data-du-current]'), true);
      show($(box, '[data-du-removed]'), false);
      show($(box, '[data-du-remove]'), true);
    }
  });

  function banner(form, msg) {
    var el = form.querySelector('.du-banner');
    if (!el) {
      el = document.createElement('div');
      el.className = 'alert alert-warning du-banner';
      el.setAttribute('role', 'alert');
      form.insertBefore(el, form.firstChild);
    }
    el.textContent = msg;
    el.scrollIntoView({ behavior: 'smooth', block: 'center' });
  }

  // Enregistrement : pas pendant un envoi, et jamais plus de 4 Mo de fichiers vers le serveur.
  document.addEventListener('submit', function (ev) {
    var form = ev.target;
    if (pending > 0 && form.querySelector('[data-du]')) {
      ev.preventDefault();
      banner(form, 'Un fichier est encore en cours d’envoi : attendez la fin de la barre de progression, puis enregistrez.');
      return;
    }
    var total = 0;
    Array.prototype.forEach.call(form.querySelectorAll('input[type="file"][name]'), function (input) {
      Array.prototype.forEach.call(input.files || [], function (f) { total += f.size; });
    });
    if (total > SERVER_LIMIT) {
      ev.preventDefault();
      banner(form, 'Fichiers trop lourds pour un seul enregistrement (' + mo(total) + ', 4 Mo maximum) : ' +
                   'enregistrez-les un par un, ou réduisez leur taille.');
    }
  }, true);

  window.addEventListener('beforeunload', function (ev) {
    if (pending > 0) { ev.preventDefault(); ev.returnValue = ''; }
  });
})();
