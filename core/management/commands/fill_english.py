"""Propose une traduction anglaise pour chaque champ <champ>_en vide, sans rien écraser.

    python manage.py fill_english           # affiche les propositions, n'enregistre rien
    python manage.py fill_english --apply   # enregistre (uniquement les champs anglais vides)

Les propositions viennent de _english.py (texte français exact → anglais). Relisez-les
ensuite dans l'admin (onglet EN de chaque champ).
"""
from django.core.management.base import BaseCommand
from django.db import transaction
from modeltranslation.translator import translator

from ._english import ENGLISH


class Command(BaseCommand):
    help = 'Propose (et avec --apply, enregistre) la traduction anglaise des champs _en vides.'

    def add_arguments(self, parser):
        parser.add_argument('--apply', action='store_true',
                            help='Enregistrer les propositions (champs anglais vides uniquement).')

    def handle(self, *args, apply=False, **options):
        proposals, missing = [], []
        for model in translator.get_registered_models():
            fields = translator.get_options_for_model(model).fields
            for obj in model._default_manager.order_by('pk'):
                for name in fields:
                    fr = getattr(obj, f'{name}_fr')
                    en = getattr(obj, f'{name}_en')
                    if not fr or en:  # rien à traduire, ou déjà traduit : on n'y touche pas
                        continue
                    label = f'{model._meta.verbose_name} #{obj.pk} · {name}'
                    if fr in ENGLISH:
                        proposals.append((obj, name, label, fr, ENGLISH[fr]))
                    else:
                        missing.append((label, fr))

        for _obj, _name, label, fr, en in proposals:
            self.stdout.write(self.style.MIGRATE_LABEL(label))
            self.stdout.write(f'  FR  {fr}')
            self.stdout.write(self.style.SUCCESS(f'  EN  {en}'))
        if missing:
            self.stdout.write(self.style.WARNING(f'\nSans proposition ({len(missing)}) : à traduire dans l’admin.'))
            for label, fr in missing:
                self.stdout.write(f'  {label} : {fr}')

        self.stdout.write('')
        if not proposals:
            self.stdout.write('Aucun champ anglais vide avec une proposition.')
            return
        if not apply:
            self.stdout.write(self.style.NOTICE(
                f'{len(proposals)} proposition(s). Rien n’a été enregistré : relancez avec --apply pour les enregistrer.'))
            return
        with transaction.atomic():
            for obj, name, _label, _fr, en in proposals:
                # Relu juste avant l'écriture : un champ rempli entre-temps n'est jamais écrasé.
                current = type(obj)._default_manager.filter(pk=obj.pk).values_list(f'{name}_en', flat=True).first()
                if not current:
                    type(obj)._default_manager.filter(pk=obj.pk).update(**{f'{name}_en': en})
        self.stdout.write(self.style.SUCCESS(f'{len(proposals)} traduction(s) enregistrée(s). Relisez-les dans l’admin.'))
