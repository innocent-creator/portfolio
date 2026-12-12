from django.core.management import call_command
from django.test import Client, TestCase, override_settings
from django.utils import timezone

from .models import BudgetRange, ContactMessage, Project, SiteConfig, Testimonial
from .templatetags.site_extras import emphasis, img_src

TEST_SETTINGS = dict(SECURE_SSL_REDIRECT=False, STORAGES={
    'default': {'BACKEND': 'django.core.files.storage.InMemoryStorage'},
    'staticfiles': {'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage'},
})


@override_settings(**TEST_SETTINGS)
class PublicSiteTests(TestCase):
    def setUp(self):
        call_command('seed_demo', verbosity=0)

    def test_home_renders_all_sections(self):
        html = self.client.get('/').content.decode()
        for anchor in ('id="top"', 'id="about"', 'id="services"', 'id="work"', 'id="process"',
                       'id="avis"', 'id="contact"', 'data-marquee'):
            self.assertIn(anchor, html)
        # Bandeau des technologies : 2 listes identiques, la 2e décorative.
        marquee = html.split('data-marquee')[1].split('</div>')[0]
        self.assertEqual(marquee.count('<li>Django</li>'), 2)
        self.assertIn('<ul class="loop__group marquee__list" aria-hidden="true">', marquee)
        self.assertIn('<em>produits web</em>', html)
        self.assertNotIn('href="#"', html)
        self.assertNotIn('id="loader"', html)

    def test_unpublished_project_hidden(self):
        Project.objects.filter(titre='Système de réservation').update(visible=False)
        self.assertNotContains(self.client.get('/'), 'Système de réservation')

    def test_testimonials_section_hidden_when_none_published(self):
        Testimonial.objects.update(visible=False)
        html = self.client.get('/').content.decode()
        self.assertNotIn('id="avis"', html)
        self.assertNotIn('href="#avis"', html)

    def test_project_loop_with_three_or_more(self):
        html = self.client.get('/').content.decode()
        self.assertIn('data-project-loop', html)
        clone = html.split('<div class="loop__group" aria-hidden="true">')
        # 2 boucles (photo + projets) → 2 copies décoratives
        self.assertEqual(len(clone), 3)
        projects_clone = clone[2].split('</section>')[0]
        self.assertIn('tabindex="-1"', projects_clone)
        self.assertNotIn('<a href="https://example.com/b2b" target="_blank" rel="noopener">', projects_clone)
        # Une seule carte « Stack » lisible par les lecteurs d'écran
        self.assertEqual(html.count('band-card--stack"'), 1)

    def test_grid_when_fewer_than_three_projects(self):
        Project.objects.exclude(titre__in=['Plateforme e-commerce B2B', 'Dashboard analytics']).update(visible=False)
        html = self.client.get('/').content.decode()
        self.assertNotIn('data-project-loop', html)
        self.assertIn('grid--featured', html)
        self.assertIn('Dashboard analytics', html)

    def test_no_template_comment_leaks(self):
        html = self.client.get('/').content.decode()
        self.assertNotIn('{#', html)
        self.assertNotIn('copie décorative', html)

    def test_footer_driven_by_admin(self):
        footer = self.client.get('/').content.decode().split('<footer')[1]
        self.assertIn(f'© {timezone.now().year} Innocent ATCHA — Développeur fullstack, Bénin', footer)
        self.assertIn('Des applications web solides', footer)
        for anchor in ('#about', '#services', '#work', '#process', '#avis', '#contact', '#top'):
            self.assertIn(f'href="{anchor}"', footer)
        self.assertIn('mailto:contact@example.com', footer)
        self.assertNotIn('WhatsApp', footer)

        SiteConfig.objects.update(whatsapp='https://wa.me/22900000000', footer_texte='')
        footer = self.client.get('/').content.decode().split('<footer')[1]
        self.assertIn('href="https://wa.me/22900000000"', footer)
        self.assertIn(f'© {timezone.now().year} Innocent ATCHA</p>', footer)

    def _avis(self):
        return self.client.get('/').content.decode().split('id="avis"')[1].split('</section>')[0]

    def test_testimonials_layout_follows_count(self):
        html = self._avis()
        self.assertIn('quotes quotes--three', html)
        self.assertNotIn('quotes-more', html)
        self.assertIn('<em>clients</em>', html)
        self.assertIn('href="https://example.com/" target="_blank" rel="noopener">TechBenin Solutions</a>', html)
        self.assertIn('Projet : Plateforme e-commerce B2B', html)
        self.assertIn('>KA</span>', html)  # initiales sans photo
        Testimonial.objects.create(nom_client='Ada Lovelace', poste='CTO', texte='Bien.', ordre=9)
        self.assertIn('quotes-more', self._avis())
        Testimonial.objects.exclude(en_vedette=True).exclude(nom_client='Ada Lovelace').update(visible=False)
        self.assertIn('quotes quotes--two', self._avis())
        Testimonial.objects.filter(nom_client='Ada Lovelace').update(visible=False)
        self.assertIn('quotes quotes--one', self._avis())

    def test_testimonial_length_validation(self):
        from django.core.exceptions import ValidationError
        t = Testimonial(nom_client='X', poste='Y', texte='a' * 250, en_vedette=False)
        with self.assertRaises(ValidationError):
            t.full_clean()
        t.en_vedette = True
        t.full_clean()  # 250 ≤ 280
        t.texte = 'a' * 281
        with self.assertRaises(ValidationError):
            t.full_clean()

    def test_about_fact_card(self):
        about = self.client.get('/').content.decode().split('id="about"')[1].split('</section>')[0]
        for value in ('Basé au Bénin', 'Français · Anglais', 'Disponible', 'GMT+1', '3+ ans', 'Django · FastAPI'):
            self.assertIn(value, about)
        self.assertNotIn('class="chip"', about)
        SiteConfig.objects.update(fuseau_horaire='', disponible=False)
        about = self.client.get('/').content.decode().split('id="about"')[1].split('</section>')[0]
        self.assertNotIn('Fuseau horaire', about)
        self.assertIn('Indisponible', about)

    def test_admin_warns_on_long_service_description(self):
        from django.contrib.auth.models import User
        from .models import Service
        Service.objects.filter(pk=Service.objects.first().pk).update(description='x' * 130)
        self.client.force_login(User.objects.create_superuser('admin', 'a@example.invalid', 'pw-test-123'))
        html = self.client.get('/admin/core/service/').content.decode()
        self.assertIn('Description trop longue', html)
        self.assertIn('⚠ 130 / 120', html)

    def test_logo_inline_in_menu_and_footer(self):
        html = self.client.get('/').content.decode()
        self.assertEqual(html.count('aria-label="Innocent ATCHA — accueil"'), 2)
        self.assertEqual(html.count('class="logo__mark"'), 2)
        self.assertIn('stroke="var(--logo-accent, #22d3ee)"', html)
        self.assertIn('class="logo logo--footer"', html)
        self.assertNotIn('logo__dot', html)
        self.assertIn('/static/img/og-image.png', html)
        self.assertIn('img/favicon-32.png?v=', html)

    def test_assets_are_cache_busted(self):
        html = self.client.get('/').content.decode()
        self.assertRegex(html, r'href="/static/css/site\.css\?v=[0-9a-f]{10}"')
        self.assertRegex(html, r'src="/static/js/site\.js\?v=[0-9a-f]{10}"')

    def test_minimal_admin_renders_without_empty_blocks(self):
        call_command('seed_demo', minimal=True, verbosity=0)
        html = self.client.get('/').content.decode()
        self.assertEqual(self.client.get('/').status_code, 200)
        for absent in ('id="about"', 'id="services"', 'id="avis"', 'id="process"', 'class="badge"',
                       'class="stats"', 'marquee', 'float-card', 'href="#"', 'name="budget"'):
            self.assertNotIn(absent, html)
        self.assertIn('Projet seul', html)


@override_settings(**TEST_SETTINGS)
class ContactFormTests(TestCase):
    def setUp(self):
        call_command('seed_demo', verbosity=0)
        self.client = Client(enforce_csrf_checks=True)
        self.token = self._token()

    def _token(self):
        self.client.get('/')
        return self.client.cookies['csrftoken'].value

    def _post(self, data, json=False):
        headers = {'HTTP_ACCEPT': 'application/json'} if json else {}
        return self.client.post('/contact/', {'csrfmiddlewaretoken': self.token, **data}, **headers)

    def test_valid_message_saved_with_budget(self):
        budget = BudgetRange.objects.first().libelle
        r = self._post({'nom': 'Ada', 'email': 'ada@example.com', 'budget': budget,
                        'message': 'Une app de réservation.'})
        self.assertRedirects(r, '/#contact', fetch_redirect_response=False)
        msg = ContactMessage.objects.get()
        self.assertEqual(msg.budget, budget)
        self.assertContains(self.client.get('/'), 'votre message est bien parti')

    def test_json_errors(self):
        r = self._post({'nom': '', 'email': 'pas-un-email', 'message': 'court'}, json=True)
        self.assertEqual(r.status_code, 400)
        self.assertEqual(set(r.json()['errors']), {'nom', 'email', 'message'})
        self.assertFalse(ContactMessage.objects.exists())

    def test_unknown_budget_rejected(self):
        r = self._post({'nom': 'Ada', 'email': 'ada@example.com', 'budget': '1 M€',
                        'message': 'Une app de réservation.'}, json=True)
        self.assertIn('budget', r.json()['errors'])

    def test_honeypot_not_saved(self):
        r = self._post({'nom': 'Bot', 'email': 'bot@example.com', 'website': 'spam',
                        'message': 'Achetez maintenant !!!'}, json=True)
        self.assertTrue(r.json()['success'])
        self.assertFalse(ContactMessage.objects.exists())

    def test_csrf_required(self):
        r = Client(enforce_csrf_checks=True).post('/contact/', {'nom': 'x'})
        self.assertEqual(r.status_code, 403)


class FilterTests(TestCase):
    def test_emphasis_escapes_html(self):
        self.assertEqual(emphasis('<b>Des</b> *résultats*'), '&lt;b&gt;Des&lt;/b&gt; <em>résultats</em>')

    def test_cloudinary_transform(self):
        class Img:
            url = 'https://res.cloudinary.com/demo/image/upload/v1/media/p.jpg'
        self.assertEqual(img_src(Img(), 400),
                         'https://res.cloudinary.com/demo/image/upload/w_400,c_limit,f_auto,q_auto/v1/media/p.jpg')
