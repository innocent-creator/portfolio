from django.db import migrations, models


class Migration(migrations.Migration):
    """Image de partage par langue : og_image devient og_image_fr (image actuelle conservée)."""

    dependencies = [
        ('core', '0014_translations'),
    ]

    operations = [
        migrations.RenameField(model_name='siteconfig', old_name='og_image', new_name='og_image_fr'),
        migrations.AlterField(
            model_name='siteconfig',
            name='og_image_fr',
            field=models.ImageField(blank=True, null=True, upload_to='seo/',
                                    verbose_name='Image de partage (Open Graph) — français',
                                    help_text='Pages /fr/. Recadrée automatiquement en 1200×630 (Cloudinary). '
                                              'Vide = image par défaut (logo + nom).'),
        ),
        migrations.AddField(
            model_name='siteconfig',
            name='og_image_en',
            field=models.ImageField(blank=True, null=True, upload_to='seo/',
                                    verbose_name='Image de partage (Open Graph) — anglais',
                                    help_text='Pages /en/. Vide = image française.'),
        ),
    ]
