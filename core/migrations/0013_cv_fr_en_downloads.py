import core.models
import core.storage
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0012_cv_raw_storage'),
    ]

    operations = [
        # Renommage (et non suppression + ajout) : le CV déjà chargé devient la version française.
        migrations.RenameField(model_name='siteconfig', old_name='cv', new_name='cv_fr'),
        migrations.AlterField(
            model_name='siteconfig',
            name='cv_fr',
            field=models.FileField(blank=True, help_text='PDF, 5 Mo maximum. Sans CV, les boutons « CV » du site sont masqués.', null=True, storage=core.storage.get_raw_storage, upload_to='cv/', validators=[core.models.validate_cv_pdf], verbose_name='CV (français)'),
        ),
        migrations.AddField(
            model_name='siteconfig',
            name='cv_en',
            field=models.FileField(blank=True, help_text='PDF, 5 Mo maximum. Vide = la version française est proposée.', null=True, storage=core.storage.get_raw_storage, upload_to='cv/', validators=[core.models.validate_cv_pdf], verbose_name='CV (anglais)'),
        ),
        migrations.AddField(
            model_name='siteconfig',
            name='cv_fr_taille',
            field=models.PositiveIntegerField(blank=True, editable=False, null=True, verbose_name='Taille du CV français (octets)'),
        ),
        migrations.AddField(
            model_name='siteconfig',
            name='cv_en_taille',
            field=models.PositiveIntegerField(blank=True, editable=False, null=True, verbose_name='Taille du CV anglais (octets)'),
        ),
        migrations.AddField(
            model_name='siteconfig',
            name='cv_updated_at',
            field=models.DateTimeField(blank=True, editable=False, null=True, verbose_name='CV mis à jour le'),
        ),
        migrations.CreateModel(
            name='CVDownload',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('date', models.DateTimeField(auto_now_add=True, db_index=True, verbose_name='Date')),
                ('langue', models.CharField(choices=[('fr', 'Français'), ('en', 'Anglais')], max_length=2, verbose_name='Langue')),
                ('referent', models.CharField(blank=True, help_text='Site et chemin de la page d’origine du clic, sans paramètres.', max_length=200, verbose_name='Page d’origine')),
            ],
            options={
                'verbose_name': 'Téléchargement du CV',
                'verbose_name_plural': 'Téléchargements du CV',
                'ordering': ['-date'],
            },
        ),
    ]
