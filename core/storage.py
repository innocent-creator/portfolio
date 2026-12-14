"""Stockage des fichiers envoyés depuis l'admin.

- Images : STORAGES['default'] (Cloudinary, type « image »).
- Autres fichiers (CV en PDF, SVG, ICO…) : STORAGES['raw'] (Cloudinary, type « raw »).
  MediaCloudinaryStorage n'accepte que des images.

Aucune écriture sur le disque en production : le système de fichiers de Vercel est en
lecture seule. Voir STORAGES dans portfolio/settings.py.
"""
import os

from django.core.files.storage import storages
from django.core.signals import setting_changed
from django.dispatch import receiver
from django.utils.functional import LazyObject, empty

from cloudinary_storage.storage import RESOURCE_TYPES, RawMediaCloudinaryStorage


class RawCloudinaryStorage(RawMediaCloudinaryStorage):
    """Fichiers non-images sur Cloudinary (type « raw »).

    Un fichier « raw » garde son extension dans son identifiant (« media/cv/cv_x1y2.pdf »).
    Un fichier envoyé autrefois comme image n'en a pas (« media/cv/cv_x1y2 ») : il reste
    servi comme image, son URL ne change pas.
    """

    def _get_resource_type(self, name):
        return RESOURCE_TYPES['RAW'] if os.path.splitext(name)[1] else RESOURCE_TYPES['IMAGE']


class _RawStorage(LazyObject):
    """STORAGES['raw'], résolu à la première utilisation (et à nouveau si STORAGES change)."""

    def _setup(self):
        self._wrapped = storages['raw']


raw_storage = _RawStorage()


def get_raw_storage():
    """Pour FileField(storage=…) : une fonction, pour que les migrations ne figent pas le backend."""
    return raw_storage


@receiver(setting_changed)
def _reset_raw_storage(*, setting, **kwargs):
    if setting == 'STORAGES':
        raw_storage._wrapped = empty
