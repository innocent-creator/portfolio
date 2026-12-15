"""Envoi direct navigateur → Cloudinary pour les fichiers de l'admin.

Pourquoi : sur Vercel, une requête vers la fonction Django ne peut pas dépasser 4,5 Mo
(au-delà : « 413 FUNCTION_PAYLOAD_TOO_LARGE »). Un formulaire avec deux CV et une photo
dépasse vite cette limite, et l'envoi serveur → Cloudinary allongeait l'enregistrement.

Déroulé (admin/js/direct-upload.js) :
1. le navigateur demande une signature à `sign` (staff uniquement) : l'identifiant
   Cloudinary est choisi par le serveur, l'API secret ne quitte jamais le serveur ;
2. il envoie le fichier directement à l'API Cloudinary (barre de progression) ;
3. `verify` relit le fichier chez Cloudinary (taille, type, en-tête PDF) et renvoie un
   jeton signé par Django ; un fichier refusé est supprimé de Cloudinary ;
4. le formulaire de l'admin n'envoie que ce jeton (du texte) : `DirectUploadField` le
   vérifie et enregistre le nom du fichier, sans aucun appel réseau à l'enregistrement.

Hors Cloudinary (développement local sans identifiants), l'admin garde le champ fichier
classique.
"""
import os
import secrets
import time
import urllib.request

from django import forms
from django.conf import settings
from django.core import signing
from django.http import JsonResponse
from django.template.loader import render_to_string
from django.utils.text import capfirst, slugify
from django.views.decorators.http import require_POST

MB = 1024 * 1024
IMAGE_MAX_MB = 8
IMAGE_FORMATS = ('jpg', 'jpeg', 'png', 'webp', 'gif', 'avif', 'heic', 'heif')
TOKEN_SALT = 'core.direct_upload'
TOKEN_MAX_AGE = 24 * 3600
NETWORK_TIMEOUT = 8  # secondes, pour chaque appel à Cloudinary depuis le serveur

# Champs concernés : « app.modèle.champ » → type. Les CV sont des PDF (Cloudinary « raw »).
FIELDS = {
    'core.siteconfig.photo': 'image',
    'core.siteconfig.og_image_fr': 'image',
    'core.siteconfig.og_image_en': 'image',
    'core.siteconfig.cv_fr': 'pdf',
    'core.siteconfig.cv_en': 'pdf',
    'core.project.image': 'image',
    'core.projectimage.image': 'image',
    'core.testimonial.photo': 'image',
}


def _max_mb(kind):
    from .models import CV_MAX_MB
    return CV_MAX_MB if kind == 'pdf' else IMAGE_MAX_MB


def enabled():
    """Envoi direct actif : identifiants Cloudinary présents et médias stockés sur Cloudinary."""
    backend = settings.STORAGES.get('default', {}).get('BACKEND', '')
    return bool(getattr(settings, 'USE_CLOUDINARY', False)) and 'Cloudinary' in backend


def _credentials():
    c = settings.CLOUDINARY_STORAGE
    return c['CLOUD_NAME'], c['API_KEY'], c['API_SECRET']


def _mo(n):
    return f'{n / MB:.1f}'.replace('.', ',')


class Spec:
    """Ce qu'accepte un champ : type, taille maximale, dossier Cloudinary."""

    def __init__(self, key):
        from django.apps import apps
        if key not in FIELDS:
            raise KeyError(key)
        app_label, model_name, field_name = key.split('.')
        self.key = key
        self.model = apps.get_model(app_label, model_name)
        self.field = self.model._meta.get_field(field_name)
        self.kind = FIELDS[key]
        self.max_mb = _max_mb(self.kind)
        self.max_bytes = self.max_mb * MB
        self.resource_type = 'raw' if self.kind == 'pdf' else 'image'
        # Même dossier que l'envoi par Django : préfixe MEDIA_URL (« media/ ») + upload_to.
        prefix = settings.MEDIA_URL.strip('/')
        self.folder = '/'.join(p for p in (prefix, str(self.field.upload_to).strip('/')) if p)
        self.accept = 'application/pdf,.pdf' if self.kind == 'pdf' else 'image/*'

    def can_edit(self, user):
        opts = self.model._meta
        return (user.is_active and user.is_staff and (
            user.has_perm(f'{opts.app_label}.change_{opts.model_name}')
            or user.has_perm(f'{opts.app_label}.add_{opts.model_name}')))

    def check_name_and_size(self, filename, size):
        """Validation avant l'envoi (le navigateur fait la même) : message en clair ou None."""
        ext = os.path.splitext(filename or '')[1].lower().lstrip('.')
        if self.kind == 'pdf' and ext != 'pdf':
            return 'Le CV doit être un fichier PDF (.pdf).'
        if self.kind == 'image' and ext not in IMAGE_FORMATS:
            return 'Choisissez une image (JPG, PNG, WebP, GIF, AVIF ou HEIC).'
        if size is not None and size > self.max_bytes:
            return f'Fichier trop lourd : {_mo(size)} Mo, {self.max_mb} Mo maximum.'
        if size is not None and size <= 0:
            return 'Ce fichier est vide.'
        return None


# ── Vues (admin) ──────────────────────────────────────────────────────

def _error(message, status=400):
    return JsonResponse({'error': message}, status=status)


def _staff_spec(request):
    """(spec, None) ou (None, réponse d'erreur)."""
    if not (request.user.is_authenticated and request.user.is_active and request.user.is_staff):
        return None, _error('Session expirée : reconnectez-vous à l’admin.', 403)
    if not enabled():
        return None, _error('Envoi direct indisponible : Cloudinary n’est pas configuré.', 503)
    try:
        spec = Spec(request.POST.get('field', ''))
    except (KeyError, ValueError, LookupError):
        return None, _error('Champ inconnu.')
    if not spec.can_edit(request.user):
        return None, _error('Vous n’avez pas le droit de modifier ce contenu.', 403)
    return spec, None


@require_POST
def sign_view(request):
    """Paramètres signés pour un envoi direct. L'API secret n'est jamais renvoyé."""
    spec, err = _staff_spec(request)
    if err:
        return err
    filename = request.POST.get('filename', '')
    try:
        size = int(request.POST.get('size', ''))
    except ValueError:
        size = None
    problem = spec.check_name_and_size(filename, size)
    if problem:
        return _error(problem)

    cloud_name, api_key, api_secret = _credentials()
    stem = slugify(os.path.splitext(os.path.basename(filename))[0])[:40] or 'fichier'
    public_id = f'{stem}_{secrets.token_hex(4)}'
    if spec.kind == 'pdf':
        public_id += '.pdf'  # un fichier « raw » garde son extension (voir core/storage.py)
    params = {
        'timestamp': int(time.time()),
        'folder': spec.folder,
        'public_id': public_id,
        'tags': 'media',
        'overwrite': 'false',
    }
    if spec.kind == 'image':
        params['allowed_formats'] = ','.join(IMAGE_FORMATS)
        # Stocké déjà allégé : 2560 px maximum, qualité automatique. Le site sert ensuite
        # chaque image à la bonne taille avec f_auto,q_auto (voir site_extras.img_src).
        params['transformation'] = 'c_limit,w_2560,h_2560,q_auto:good'
    import cloudinary.utils
    params['signature'] = cloudinary.utils.api_sign_request(params, api_secret)
    params['api_key'] = api_key
    return JsonResponse({
        'url': f'https://api.cloudinary.com/v1_1/{cloud_name}/{spec.resource_type}/upload',
        'fields': params,
    })


def _fetch_head(url, n=1024):
    req = urllib.request.Request(url, headers={'Range': f'bytes=0-{n - 1}'})
    with urllib.request.urlopen(req, timeout=NETWORK_TIMEOUT) as resp:  # noqa: S310 (URL Cloudinary)
        return resp.read(n)


def _destroy(public_id, resource_type):
    import cloudinary.uploader
    try:
        cloudinary.uploader.destroy(public_id, resource_type=resource_type, invalidate=True,
                                    timeout=NETWORK_TIMEOUT)
    except Exception:  # noqa: BLE001 — le fichier refusé reste orphelin, sans conséquence
        pass


@require_POST
def verify_view(request):
    """Relit le fichier envoyé chez Cloudinary et renvoie le jeton à mettre dans le formulaire."""
    spec, err = _staff_spec(request)
    if err:
        return err
    public_id = request.POST.get('public_id', '')
    if not public_id.startswith(spec.folder + '/') or '..' in public_id:
        return _error('Fichier inattendu : recommencez l’envoi.')

    import cloudinary.api
    _credentials_configured()
    try:
        info = cloudinary.api.resource(public_id, resource_type=spec.resource_type, timeout=NETWORK_TIMEOUT)
    except cloudinary.api.NotFound:
        return _error('Fichier introuvable sur Cloudinary : recommencez l’envoi.')
    except Exception:  # noqa: BLE001
        return _error('Cloudinary ne répond pas : réessayez dans un instant.', 502)

    size = int(info.get('bytes') or 0)
    problem = None
    if size > spec.max_bytes:
        problem = f'Fichier trop lourd : {_mo(size)} Mo, {spec.max_mb} Mo maximum.'
    elif spec.kind == 'image' and (info.get('format') or '').lower() not in IMAGE_FORMATS:
        problem = 'Ce fichier n’est pas une image acceptée.'
    elif spec.kind == 'pdf':
        try:
            if b'%PDF-' not in _fetch_head(info['secure_url']):
                problem = 'Ce fichier n’est pas un PDF valide.'
        except Exception:  # noqa: BLE001
            return _error('Cloudinary ne répond pas : réessayez dans un instant.', 502)
    if problem:
        _destroy(public_id, spec.resource_type)
        return _error(problem)

    ref = {'k': spec.key, 'n': public_id, 'b': size}
    if spec.kind == 'image':
        ref.update(w=info.get('width'), h=info.get('height'))
    return JsonResponse({
        'token': signing.dumps(ref, salt=TOKEN_SALT, compress=True),
        'name': public_id.rsplit('/', 1)[-1],
        'size': _mo(size) + ' Mo' if size >= MB else f'{max(1, round(size / 1024))} Ko',
        'url': info.get('secure_url', ''),
    })


def _credentials_configured():
    """cloudinary.config() rempli (django-cloudinary-storage le fait à son import)."""
    import cloudinary
    if not cloudinary.config().api_key:
        cloud_name, api_key, api_secret = _credentials()
        cloudinary.config(cloud_name=cloud_name, api_key=api_key, api_secret=api_secret, secure=True)


# ── Champ de formulaire ───────────────────────────────────────────────

class UploadedName(str):
    """Nom du fichier envoyé, avec ses infos (taille, dimensions) pour Model.save()."""
    upload_meta = None


def upload_meta(fieldfile):
    """Infos d'un fichier tout juste envoyé en direct ({'b': octets, 'w', 'h'}), sinon None."""
    return getattr(getattr(fieldfile, 'name', None), 'upload_meta', None)


class DirectUploadWidget(forms.Widget):
    template_name = ''  # rendu par render() ci-dessous
    needs_multipart_form = False  # le formulaire n'envoie plus de fichier

    class Media:
        js = ('admin/js/direct-upload.js',)
        css = {'all': ('admin/css/direct-upload.css',)}

    def __init__(self, spec, attrs=None):
        super().__init__(attrs)
        self.spec = spec

    def value_from_datadict(self, data, files, name):
        token = (data.get(name) or '').strip()
        if token:
            return token
        if data.get(f'{name}__clear') == '1':
            return False
        return None

    def value_omitted_from_data(self, data, files, name):
        return name not in data and f'{name}__clear' not in data

    def render(self, name, value, attrs=None, renderer=None):
        from django.urls import reverse
        current, token = None, ''
        if isinstance(value, str) and value:
            # Formulaire réaffiché (erreur sur un autre champ) : l'envoi déjà fait est conservé.
            try:
                ref = signing.loads(value, salt=TOKEN_SALT, max_age=TOKEN_MAX_AGE)
                token = value
                current = {'url': '', 'name': os.path.basename(ref['n']), 'pending': True}
            except (signing.BadSignature, KeyError, TypeError):
                pass
        elif value and hasattr(value, 'url'):
            try:
                url = value.url
            except ValueError:
                url = ''
            current = {'url': url, 'name': os.path.basename(value.name)}
            if self.spec.kind == 'image' and '/upload/' in url:
                current['thumb'] = url.replace('/upload/', '/upload/w_240,h_240,c_limit,f_auto,q_auto/', 1)
        current = {'url': '', 'thumb': '', 'name': '', 'pending': False, **(current or {})} if current else None
        attrs = self.build_attrs(self.attrs, attrs)
        return render_to_string('admin/widgets/direct_upload.html', {
            'name': name,
            'id': attrs.get('id') or f'id_{name}',
            'spec': self.spec,
            'current': current,
            'token': token,
            'required': self.is_required,
            'sign_url': reverse('direct_upload_sign'),
            'verify_url': reverse('direct_upload_verify'),
        })


class DirectUploadField(forms.FileField):
    """Reçoit un jeton (texte) au lieu d'un fichier ; le fichier est déjà sur Cloudinary."""

    default_error_messages = {
        'invalid_token': 'Envoi expiré ou invalide : choisissez le fichier à nouveau.',
    }

    def __init__(self, *, key, **kwargs):
        self.spec = Spec(key)
        kwargs.pop('widget', None)
        kwargs.pop('max_length', None)
        kwargs.pop('allow_empty_file', None)
        super().__init__(widget=DirectUploadWidget(self.spec), **kwargs)

    def clean(self, data, initial=None):
        if data is False:  # « Supprimer »
            if self.required:
                raise forms.ValidationError(self.error_messages['required'], code='required')
            return False
        if not data:
            if self.required and not initial:
                raise forms.ValidationError(self.error_messages['required'], code='required')
            return initial
        try:
            ref = signing.loads(data, salt=TOKEN_SALT, max_age=TOKEN_MAX_AGE)
        except signing.BadSignature:
            raise forms.ValidationError(self.error_messages['invalid_token'], code='invalid_token')
        if not isinstance(ref, dict) or ref.get('k') != self.spec.key or not ref.get('n'):
            raise forms.ValidationError(self.error_messages['invalid_token'], code='invalid_token')
        name = UploadedName(ref['n'])
        name.upload_meta = {'b': ref.get('b'), 'w': ref.get('w'), 'h': ref.get('h')}
        return name

    def bound_data(self, data, initial):
        return initial if data in (None, False) else data

    def has_changed(self, initial, data):
        return not self.disabled and data is not None


class DirectUploadAdminMixin:
    """Pour ModelAdmin et inlines : les champs de FIELDS passent en envoi direct."""

    direct_upload_previews = ()  # champs « aperçu » en lecture seule, redondants avec le widget

    def formfield_for_dbfield(self, db_field, request, **kwargs):
        key = f'{db_field.model._meta.app_label}.{db_field.model._meta.model_name}.{db_field.name}'
        if key in FIELDS and enabled():
            return DirectUploadField(
                key=key, required=not db_field.blank, label=capfirst(db_field.verbose_name),
                help_text=db_field.help_text,
            )
        return super().formfield_for_dbfield(db_field, request, **kwargs)

    def get_fieldsets(self, request, obj=None):
        fieldsets = super().get_fieldsets(request, obj)
        if not (enabled() and self.direct_upload_previews):
            return fieldsets
        hidden = set(self.direct_upload_previews)
        return [(title, {**opts, 'fields': [f for f in opts['fields'] if f not in hidden]})
                for title, opts in fieldsets]
