from django.core.management import call_command
from django.test import Client, TestCase, override_settings
from django.utils import timezone

from .models import BudgetRange, ContactMessage, Project, Service, SiteConfig, Testimonial
from .templatetags.site_extras import emphasis, img_src

TEST_SETTINGS = dict(SECURE_SSL_REDIRECT=False, STORAGES={
    'default': {'BACKEND': 'django.core.files.storage.InMemoryStorage'},
    'raw': {'BACKEND': 'django.core.files.storage.InMemoryStorage'},
    'staticfiles': {'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage'},
})


@override_settings(**TEST_SETTINGS)
class PublicSiteTests(TestCase):
    def setUp(self):
        call_command('seed_demo', verbosity=0)

    def test_home_renders_all_sections(self):
        html = self.client.get('/fr/').content.decode()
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
        self.assertNotContains(self.client.get('/fr/'), 'Système de réservation')

    def test_testimonials_section_hidden_when_none_published(self):
        Testimonial.objects.update(visible=False)
        html = self.client.get('/fr/').content.decode()
        self.assertNotIn('id="avis"', html)
        self.assertNotIn('href="#avis"', html)

    def test_project_loop_with_three_or_more(self):
        html = self.client.get('/fr/').content.decode()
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
        html = self.client.get('/fr/').content.decode()
        self.assertNotIn('data-project-loop', html)
        self.assertIn('grid--featured', html)
        self.assertIn('Dashboard analytics', html)

    def test_no_template_comment_leaks(self):
        html = self.client.get('/fr/').content.decode()
        self.assertNotIn('{#', html)
        self.assertNotIn('copie décorative', html)

    def test_footer_driven_by_admin(self):
        footer = self.client.get('/fr/').content.decode().split('<footer')[1]
        self.assertIn(f'© {timezone.now().year} Innocent ATCHA — Développeur fullstack, Bénin', footer)
        self.assertIn('Des applications web solides', footer)
        for anchor in ('#about', '#services', '#work', '#process', '#avis', '#contact', '#top'):
            self.assertIn(f'href="{anchor}"', footer)
        self.assertIn('mailto:contact@example.com', footer)
        self.assertNotIn('WhatsApp', footer)

        SiteConfig.objects.update(whatsapp='https://wa.me/22900000000', footer_texte='')
        footer = self.client.get('/fr/').content.decode().split('<footer')[1]
        self.assertIn('href="https://wa.me/22900000000"', footer)
        self.assertIn(f'© {timezone.now().year} Innocent ATCHA</p>', footer)

    def _avis(self):
        return self.client.get('/fr/').content.decode().split('id="avis"')[1].split('</section>')[0]

    def test_reviews_title_from_real_data(self):
        html = self._avis()
        # 3 avis de démo : notes 5, 5, 4 → 4,7
        self.assertIn('<em>3</em> avis, <em>4,7</em> de moyenne', html)
        self.assertIn('aria-roledescription="carrousel"', html)
        self.assertIn('aria-label="Avis 1 sur 3"', html)
        self.assertIn('aria-label="Note : 4 sur 5"', html)
        self.assertIn('1er août 2025', html)
        self.assertIn('Client fidèle', html)
        self.assertIn('>K</span>', html)  # initiale sans photo
        self.assertIn('«&nbsp;', html)
        self.assertIn('js/reviews.js?v=', self.client.get('/fr/').content.decode())
        Testimonial.objects.filter(nom_client='Emmanuel Mensah').update(visible=False)
        html = self._avis()
        self.assertNotIn('de moyenne', html)
        self.assertIn('<em>clients</em>', html)

    def test_testimonial_length_validation(self):
        from django.core.exceptions import ValidationError
        t = Testimonial(nom_client='X', poste='Y', texte='a' * 260)
        t.full_clean()
        t.texte = 'a' * 261
        with self.assertRaises(ValidationError):
            t.full_clean()

    def _section(self, anchor, url='/fr/'):
        return self.client.get(url).content.decode().split(f'id="{anchor}"')[1].split('</section>')[0]

    def test_about_bento_from_admin(self):
        about = self._section('about')
        self.assertIn('<span class="bento__title-line">Du code, oui.</span>', about)
        self.assertIn('Mais surtout des <em>résultats</em>.', about)
        for value in ('<p class="bento__big">3+</p>', 'ans à livrer des projets web en production',
                      '20+', 'projets réalisés', '15+', 'Basé au Bénin, je travaille avec le monde',
                      'Cotonou, Bénin', 'GMT+1', 'Français · Anglais', '<li class="pill">Django</li>'):
            self.assertIn(value, about)
        # Disponible : point vert, bouton vers le formulaire
        self.assertIn('Prêt pour votre prochain projet.', about)
        self.assertIn('href="#contact">Réserver un appel →</a>', about)
        self.assertNotIn('status-dot--busy', about)

    def test_about_unavailable_and_empty_data(self):
        SiteConfig.objects.update(disponible=False, fuseau_horaire='', projets_realises=0, clients_satisfaits=0)
        about = self._section('about')
        self.assertIn('status-dot--busy', about)
        self.assertIn('Actuellement complet', about)
        self.assertIn('href="#contact">Me laisser un message</a>', about)
        self.assertNotIn('Prêt pour votre prochain projet.', about)
        self.assertNotIn('Fuseau', about)
        self.assertNotIn('bento__counts', about)  # aucune réalisation : carte masquée
        SiteConfig.objects.update(indispo_titre='')
        self.assertNotIn('bento__card--navy', self._section('about'))

    def test_services_cards(self):
        from .models import Service
        services = self._section('services')
        self.assertIn('<p class="kicker">Services</p>', services)
        self.assertIn('Ce que je fais <em>pour vous</em>', services)
        self.assertEqual(services.count('class="glass service-card"'), 6)
        self.assertIn('<span class="service-card__num" aria-hidden="true">06</span>', services)
        self.assertEqual(services.count('<svg class="icon"'), 6)
        self.assertIn('href="?service=API%20REST%20%26%20microservices#contact"', services)
        Service.objects.filter(icone='api').update(icone='inconnue')  # valeur invalide → icône par défaut
        self.assertEqual(self._section('services').count('<svg class="icon"'), 6)
        SiteConfig.objects.update(services_lien='')
        self.assertNotIn('service-card__link', self._section('services'))

    def test_service_link_prefills_subject(self):
        contact = self._section('contact', '/fr/?service=Applications%20m%C3%A9tier')
        self.assertIn('<strong data-subject-label>Applications métier</strong>', contact)
        self.assertIn('name="sujet" value="Applications métier"', contact)
        # Titre inconnu : ignoré
        contact = self._section('contact', '/fr/?service=Inconnu')
        self.assertIn('class="form-subject" hidden', contact)
        # Envoi : seul un service publié est enregistré comme sujet
        data = {'nom': 'Ada', 'email': 'ada@example.com', 'message': 'Un projet de dashboard.',
                'sujet': 'Dashboards & analytics'}
        self.client.post('/fr/contact/', data, HTTP_ACCEPT='application/json')
        self.client.post('/fr/contact/', {**data, 'sujet': '<b>spam</b>'}, HTTP_ACCEPT='application/json')
        self.assertEqual(list(ContactMessage.objects.values_list('sujet', flat=True).order_by('pk')),
                         ['Dashboards & analytics', ''])

    def test_admin_warns_on_long_service_description(self):
        from django.contrib.auth.models import User
        from .models import Service
        Service.objects.filter(pk=Service.objects.first().pk).update(description='x' * 130)
        self.client.force_login(User.objects.create_superuser('admin', 'a@example.invalid', 'pw-test-123'))
        html = self.client.get('/admin/core/service/').content.decode()
        self.assertIn('Description trop longue', html)
        self.assertIn('⚠ 130 / 110', html)
        self.assertIn('<svg class="icon"', html)  # aperçu de l'icône, non échappé
        html = self.client.get(f'/admin/core/siteconfig/{SiteConfig.objects.get().pk}/change/').content.decode()
        for field in ('apropos_titre_ligne2', 'dispo_titre', 'indispo_bouton', 'lieu_titre', 'services_lien'):
            self.assertIn(f'name="{field}_fr"', html)
            self.assertIn(f'name="{field}_en"', html)
        self.assertIn('admin/js/translation-tabs.js', html)

    def test_logo_inline_in_menu_and_footer(self):
        html = self.client.get('/fr/').content.decode()
        self.assertEqual(html.count('aria-label="Innocent ATCHA — accueil"'), 2)
        self.assertEqual(html.count('class="logo__mark"'), 2)
        self.assertIn('stroke="var(--logo-accent, #22d3ee)"', html)
        self.assertIn('class="logo logo--footer"', html)
        self.assertNotIn('logo__dot', html)
        self.assertIn('/static/img/og-image.png', html)
        self.assertIn('img/favicon-32.png?v=', html)

    def test_assets_are_cache_busted(self):
        html = self.client.get('/fr/').content.decode()
        self.assertRegex(html, r'href="/static/css/site\.css\?v=[0-9a-f]{10}"')
        self.assertRegex(html, r'src="/static/js/site\.js\?v=[0-9a-f]{10}"')

    def test_minimal_admin_renders_without_empty_blocks(self):
        call_command('seed_demo', minimal=True, verbosity=0)
        html = self.client.get('/fr/').content.decode()
        self.assertEqual(self.client.get('/fr/').status_code, 200)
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
        self.client.get('/fr/')
        return self.client.cookies['csrftoken'].value

    def _post(self, data, json=False):
        headers = {'HTTP_ACCEPT': 'application/json'} if json else {}
        return self.client.post('/fr/contact/', {'csrfmiddlewaretoken': self.token, **data}, **headers)

    def test_valid_message_saved_with_budget(self):
        budget = BudgetRange.objects.first().libelle
        r = self._post({'nom': 'Ada', 'email': 'ada@example.com', 'budget': budget,
                        'message': 'Une app de réservation.'})
        self.assertRedirects(r, '/fr/#contact', fetch_redirect_response=False)
        msg = ContactMessage.objects.get()
        self.assertEqual(msg.budget, budget)
        self.assertContains(self.client.get('/fr/'), 'votre message est bien parti')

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
        r = Client(enforce_csrf_checks=True).post('/fr/contact/', {'nom': 'x'})
        self.assertEqual(r.status_code, 403)


class FilterTests(TestCase):
    def test_emphasis_escapes_html(self):
        self.assertEqual(emphasis('<b>Des</b> *résultats*'), '&lt;b&gt;Des&lt;/b&gt; <em>résultats</em>')

    def test_cloudinary_transform(self):
        class Img:
            url = 'https://res.cloudinary.com/demo/image/upload/v1/media/p.jpg'
        self.assertEqual(img_src(Img(), 400),
                         'https://res.cloudinary.com/demo/image/upload/w_400,c_limit,f_auto,q_auto/v1/media/p.jpg')


@override_settings(**TEST_SETTINGS)
class SeoTests(TestCase):
    def setUp(self):
        call_command('seed_demo', verbosity=0)

    def _json_ld(self, html):
        import json
        raw = html.split('<script type="application/ld+json">')[1].split('</script>')[0]
        return {node['@type']: node for node in json.loads(raw)['@graph']}

    def test_home_head_tags(self):
        html = self.client.get('/fr/').content.decode()
        head = html.split('</head>')[0]
        self.assertIn('<html lang="fr">', html)
        self.assertIn('<title>Innocent ATCHA — Développeur Django, FastAPI &amp; React | Bénin</title>', head)
        self.assertIn('<link rel="canonical" href="http://testserver/fr/">', head)
        for tag in ('property="og:title"', 'property="og:description"', 'property="og:url" content="http://testserver/fr/"',
                    'property="og:type" content="website"', 'property="og:image:width" content="1200"',
                    'name="twitter:card" content="summary_large_image"', 'name="twitter:image"'):
            self.assertIn(tag, head)
        self.assertNotIn('fonts.googleapis.com', head)  # polices auto-hébergées
        self.assertIn('<link rel="alternate" hreflang="en" href="http://testserver/en/">', head)
        self.assertEqual(html.count('<h1'), 1)

    def test_title_and_description_limits(self):
        from django.core.exceptions import ValidationError
        config = SiteConfig.objects.get()
        config.meta_titre = 'x' * 61
        with self.assertRaises(ValidationError):
            config.full_clean()
        config.meta_titre, config.meta_description = '', 'mot ' * 60
        config.save()
        head = self.client.get('/fr/').content.decode().split('</head>')[0]
        description = head.split('<meta name="description" content="')[1].split('"')[0]
        self.assertLessEqual(len(description), 155)
        self.assertTrue(description.endswith('…'))

    def test_json_ld_person_and_service(self):
        nodes = self._json_ld(self.client.get('/fr/').content.decode())
        person, business = nodes['Person'], nodes['ProfessionalService']
        self.assertEqual(person['name'], 'Innocent ATCHA')
        self.assertEqual(person['jobTitle'], 'Développeur fullstack')
        self.assertIn('https://www.malt.fr/', person['sameAs'])
        self.assertIn('https://github.com/', person['sameAs'])
        self.assertIn('Django', person['knowsAbout'])
        self.assertEqual(person['address'], {'@type': 'PostalAddress', 'addressLocality': 'Cotonou', 'addressCountry': 'BJ'})
        self.assertEqual(business['areaServed'], 'Worldwide')
        self.assertEqual(business['email'], 'contact@example.com')
        self.assertEqual(business['founder'], {'@id': person['@id']})
        offers = business['hasOfferCatalog']['itemListElement']
        self.assertEqual(len(offers), 6)
        self.assertEqual(offers[0]['itemOffered']['name'], 'Développement web sur mesure')
        self.assertEqual(business['hasOfferCatalog']['name'], 'Ce que je fais pour vous')

    def test_json_ld_cannot_close_script(self):
        SiteConfig.objects.update(phrase_accroche='Fin </script><script>alert(1)</script>')
        html = self.client.get('/fr/').content.decode()
        block = html.split('<script type="application/ld+json">')[1].split('</script>')[0]
        self.assertNotIn('<', block)
        self.assertEqual(self._json_ld(html)['Person']['description'], 'Fin </script><script>alert(1)</script>')

    def test_project_page(self):
        response = self.client.get('/fr/projets/plateforme-e-commerce-b2b/')
        self.assertEqual(response.status_code, 200)
        html = response.content.decode()
        self.assertEqual(html.count('<h1'), 1)
        self.assertIn('<h1 class="project-page__title">Plateforme e-commerce B2B</h1>', html)
        for heading in ('Le problème', 'La solution', 'Le résultat'):
            self.assertIn(heading, html)
        self.assertIn('<title>Plateforme e-commerce B2B — Innocent ATCHA</title>', html)
        self.assertIn('<link rel="canonical" href="http://testserver/fr/projets/plateforme-e-commerce-b2b/">', html)
        self.assertIn('property="og:type" content="article"', html)
        self.assertIn('<li class="pill">Stripe</li>', html)
        self.assertIn('href="/fr/#about"', html)  # menu : ancres de la page d'accueil
        nodes = self._json_ld(html)
        self.assertEqual([i['name'] for i in nodes['BreadcrumbList']['itemListElement']],
                         ['Innocent ATCHA', 'Projets', 'Plateforme e-commerce B2B'])
        self.assertEqual(nodes['CreativeWork']['name'], 'Plateforme e-commerce B2B')
        # La carte de la page d'accueil mène à la page interne, pas au lien externe
        home = self.client.get('/fr/').content.decode()
        self.assertIn('<a href="/fr/projets/plateforme-e-commerce-b2b/">', home)
        self.assertNotIn('href="https://example.com/b2b"', home)

    def test_project_without_case_study_has_no_page(self):
        self.assertEqual(self.client.get('/fr/projets/dashboard-analytics/').status_code, 404)
        Project.objects.filter(slug='plateforme-e-commerce-b2b').update(visible=False)
        self.assertEqual(self.client.get('/fr/projets/plateforme-e-commerce-b2b/').status_code, 404)

    def test_slug_created_from_title_and_unique(self):
        a = Project.objects.create(titre='Mon Projet Été', description='x', stack='Django')
        b = Project.objects.create(titre='Mon projet été', description='x', stack='Django')
        self.assertEqual((a.slug, b.slug), ('mon-projet-ete', 'mon-projet-ete-2'))

    def test_sitemap(self):
        response = self.client.get('/sitemap.xml')
        self.assertEqual(response.status_code, 200)
        xml = response.content.decode()
        self.assertIn('<loc>http://testserver/fr/</loc>', xml)
        self.assertIn('<loc>http://testserver/en/</loc>', xml)
        self.assertIn('<loc>http://testserver/fr/projets/plateforme-e-commerce-b2b/</loc>', xml)
        self.assertIn('<xhtml:link rel="alternate" hreflang="en" href="http://testserver/en/projects/plateforme-e-commerce-b2b/"/>', xml)
        self.assertIn('<xhtml:link rel="alternate" hreflang="x-default" href="http://testserver/fr/"/>', xml)
        self.assertNotIn('dashboard-analytics', xml)  # pas de page = pas dans le sitemap
        self.assertIn('<lastmod>', xml)

    def test_robots_txt(self):
        response = self.client.get('/robots.txt')
        self.assertEqual(response['Content-Type'], 'text/plain; charset=utf-8')
        self.assertEqual(response.content.decode(),
                         'User-agent: *\nAllow: /\nDisallow: /admin/\n\nSitemap: http://testserver/sitemap.xml\n')

    def test_share_image_is_jpeg(self):
        from types import SimpleNamespace
        from .seo import image_mime, og_image
        img = SimpleNamespace(url='https://res.cloudinary.com/demo/image/upload/v1/media/og.png')
        url = og_image(None, SiteConfig(), img, fmt='f_jpg')
        self.assertEqual(url, 'https://res.cloudinary.com/demo/image/upload/'
                              'w_1200,h_630,c_fill,g_auto,f_jpg,q_auto/v1/media/og.png')
        self.assertEqual(image_mime(url), 'image/jpeg')
        self.assertEqual(image_mime('http://testserver/static/img/og-image.png'), 'image/png')
        self.assertIn('<meta property="og:image:type" content="image/png">', self.client.get('/fr/').content.decode())

    def test_share_image_per_language(self):
        from unittest import mock
        from django.db.models.fields.files import ImageFieldFile
        cld = 'https://res.cloudinary.com/demo/image/upload/'
        with mock.patch.object(ImageFieldFile, 'url', property(lambda f: cld + 'v1/media/' + f.name)):
            SiteConfig.objects.update(og_image_fr='seo/fr.png')
            fr = self.client.get('/fr/').content.decode()
            en = self.client.get('/en/').content.decode()
            self.assertIn(f'<meta property="og:image" content="{cld}w_1200,h_630,c_fill,g_auto,f_jpg,q_auto/v1/media/seo/fr.png">', fr)
            self.assertIn('<meta property="og:image:type" content="image/jpeg">', fr)
            self.assertIn('f_jpg,q_auto/v1/media/seo/fr.png', en)  # anglais vide → image française
            self.assertIn('name="twitter:image" content="' + cld + 'w_1200,h_630,c_fill,g_auto,f_jpg', en)
            SiteConfig.objects.update(og_image_en='seo/en.png')
            en = self.client.get('/en/').content.decode()
            self.assertIn('f_jpg,q_auto/v1/media/seo/en.png', en)
            self.assertNotIn('seo/fr.png', en)
            self.assertIn('seo/fr.png', self.client.get('/fr/').content.decode())

    @override_settings(SITE_DOMAIN='exemple.dev', SITE_URL='https://exemple.dev', ALLOWED_HOSTS=['*'])
    def test_canonical_domain_everywhere(self):
        html = self.client.get('/fr/', HTTP_HOST='exemple.dev').content.decode()
        self.assertIn('<link rel="canonical" href="https://exemple.dev/fr/">', html)
        self.assertIn('content="https://exemple.dev/static/img/og-image.png"', html)
        self.assertEqual(self._json_ld(html)['Person']['url'], 'https://exemple.dev/fr/')
        xml = self.client.get('/sitemap.xml', HTTP_HOST='exemple.dev').content.decode()
        self.assertIn('<loc>https://exemple.dev/fr/projets/plateforme-e-commerce-b2b/</loc>', xml)
        self.assertIn('<loc>https://exemple.dev/en/projects/plateforme-e-commerce-b2b/</loc>', xml)
        self.assertIn('Sitemap: https://exemple.dev/sitemap.xml',
                      self.client.get('/robots.txt', HTTP_HOST='exemple.dev').content.decode())

    @override_settings(SITE_DOMAIN='exemple.dev', SITE_URL='https://exemple.dev', ALLOWED_HOSTS=['*'])
    def test_redirects_to_main_domain(self):
        import os
        from unittest import mock
        r = self.client.get('/fr/projets/plateforme-e-commerce-b2b/?a=1', HTTP_HOST='www.exemple.dev')
        self.assertEqual((r.status_code, r['Location']), (301, 'https://exemple.dev/fr/projets/plateforme-e-commerce-b2b/?a=1'))
        with mock.patch.dict(os.environ, {'VERCEL_ENV': 'production'}):
            r = self.client.get('/', HTTP_HOST='portfolio-abc.vercel.app')
            self.assertEqual((r.status_code, r['Location']), (301, 'https://exemple.dev/'))
        with mock.patch.dict(os.environ, {'VERCEL_ENV': 'preview'}):
            r = self.client.get('/fr/', HTTP_HOST='portfolio-git-x.vercel.app')
            self.assertEqual(r.status_code, 200)
            self.assertEqual(r['X-Robots-Tag'], 'noindex')
        r = self.client.get('/fr/', HTTP_HOST='exemple.dev')
        self.assertEqual(r.status_code, 200)
        self.assertFalse(r.has_header('X-Robots-Tag'))

    @override_settings(ALLOWED_HOSTS=['*'])
    def test_no_redirect_without_domain(self):
        r = self.client.get('/fr/', HTTP_HOST='portfolio-abc.vercel.app')
        self.assertEqual(r.status_code, 200)
        self.assertFalse(r.has_header('X-Robots-Tag'))

    def test_hreflang_on_every_page(self):
        head = self.client.get('/en/projects/plateforme-e-commerce-b2b/').content.decode().split('</head>')[0]
        self.assertIn('<html lang="en">', self.client.get('/en/').content.decode())
        self.assertIn('<link rel="alternate" hreflang="fr" href="http://testserver/fr/projets/plateforme-e-commerce-b2b/">', head)
        self.assertIn('<link rel="alternate" hreflang="en" href="http://testserver/en/projects/plateforme-e-commerce-b2b/">', head)
        self.assertIn('<link rel="alternate" hreflang="x-default" href="http://testserver/fr/projets/plateforme-e-commerce-b2b/">', head)
        self.assertIn('<meta property="og:locale" content="en_US">', head)
        self.assertIn('<meta property="og:locale:alternate" content="fr_FR">', head)

    def test_404_is_noindex(self):
        with self.settings(DEBUG=False):
            html = self.client.get('/fr/nexiste-pas/').content.decode()
        self.assertIn('<meta name="robots" content="noindex">', html)
        self.assertNotIn('rel="canonical"', html)

    def test_images_have_alt_size_and_lazy_loading(self):
        import re
        from django.core.files.base import ContentFile
        from .models import ProjectImage
        project = Project.objects.get(slug='plateforme-e-commerce-b2b')
        ProjectImage.objects.create(project=project, image=ContentFile(b'x', name='c.png'), alt='Panier B2B')
        for url in ('/fr/', '/fr/projets/plateforme-e-commerce-b2b/'):
            for img in re.findall(r'<img\b[^>]*>', self.client.get(url).content.decode()):
                self.assertRegex(img, r'\balt="')
                self.assertRegex(img, r'\bwidth="\d+"')
                self.assertRegex(img, r'\bheight="\d+"')
                if 'hero__photo' not in img and 'fetchpriority' not in img:
                    self.assertIn('loading="lazy"', img)


PROD_STORAGES = {
    'default': {'BACKEND': 'cloudinary_storage.storage.MediaCloudinaryStorage'},
    'raw': {'BACKEND': 'core.storage.RawCloudinaryStorage'},
    'staticfiles': {'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage'},
}


@override_settings(SECURE_SSL_REDIRECT=False)
class MediaStorageTests(TestCase):
    """Production : les fichiers envoyés vont sur Cloudinary, jamais sur le disque (lecture seule sur Vercel)."""

    def setUp(self):
        import os
        import shutil
        import tempfile
        import cloudinary
        self.media_root = tempfile.mkdtemp()
        os.chmod(self.media_root, 0o555)  # comme /var/task sur Vercel
        self.addCleanup(shutil.rmtree, self.media_root)
        self.addCleanup(os.chmod, self.media_root, 0o755)
        previous = cloudinary.config().cloud_name
        cloudinary.config(cloud_name='demo-test')
        self.addCleanup(cloudinary.config, cloud_name=previous)
        self.uploads = []

    def _fake_upload(self, content, **options):
        """Remplace l'appel réseau à Cloudinary : même identifiant que celui que Cloudinary renverrait."""
        import os
        base, ext = os.path.splitext(os.path.basename(content.name))
        public_id = f"{options.get('folder', '')}/{base}_x1y2" + (ext if options['resource_type'] == 'raw' else '')
        self.uploads.append({'resource_type': options['resource_type'], 'public_id': public_id, 'data': content.read()})
        return {'public_id': public_id}

    def _png(self):
        from io import BytesIO
        from PIL import Image
        buf = BytesIO()
        Image.new('RGB', (4, 3), '#2563eb').save(buf, 'PNG')
        return buf.getvalue()

    def test_read_only_media_root_is_really_read_only(self):
        from django.core.files.base import ContentFile
        from django.core.files.storage import FileSystemStorage
        with self.assertRaises(PermissionError):
            FileSystemStorage(location=self.media_root).save('profile/x.png', ContentFile(b'x'))

    def test_uploads_go_to_cloudinary_not_disk(self):
        import os
        from unittest import mock
        from django.core.files.uploadedfile import SimpleUploadedFile
        svg = b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1 1"/>'
        with override_settings(MEDIA_ROOT=self.media_root, STORAGES=PROD_STORAGES), \
                mock.patch('cloudinary.uploader.upload', side_effect=self._fake_upload):
            config = SiteConfig.objects.get_or_create(pk=1)[0]
            config.photo = SimpleUploadedFile('photo.png', self._png(), content_type='image/png')
            config.cv_fr = SimpleUploadedFile('cv.pdf', b'%PDF-1.4 cv', content_type='application/pdf')
            config.save()
            from core.storage import raw_storage
            svg_name = raw_storage.save('media/icons/logo.svg', SimpleUploadedFile('logo.svg', svg))

            config = SiteConfig.objects.get(pk=1)
            self.assertEqual([u['resource_type'] for u in self.uploads], ['image', 'raw', 'raw'])
            self.assertEqual(self.uploads[2]['data'], svg)
            self.assertEqual(config.photo.name, 'media/profile/photo_x1y2')
            self.assertEqual(config.cv_fr.name, 'media/cv/cv_x1y2.pdf')
            self.assertTrue(config.photo.url.startswith('https://res.cloudinary.com/demo-test/image/upload/'))
            self.assertIn('/raw/upload/', config.cv_fr.url)
            self.assertTrue(raw_storage.url(svg_name).endswith('/raw/upload/v1/media/icons/logo_x1y2.svg'))
        self.assertEqual(os.listdir(self.media_root), [])  # rien d'écrit sur le disque

    def test_old_cv_sent_as_image_keeps_its_url(self):
        with override_settings(STORAGES=PROD_STORAGES):
            SiteConfig.objects.get_or_create(pk=1)
            SiteConfig.objects.filter(pk=1).update(cv_fr='media/cv/ancien_cv')  # envoyé avant, sans extension
            self.assertIn('/image/upload/', SiteConfig.objects.get(pk=1).cv_fr.url)

    def test_project_capture_dimensions_without_disk(self):
        import os
        from unittest import mock
        from django.core.files.uploadedfile import SimpleUploadedFile
        from .models import ProjectImage
        with override_settings(MEDIA_ROOT=self.media_root, STORAGES=PROD_STORAGES), \
                mock.patch('cloudinary.uploader.upload', side_effect=self._fake_upload):
            project = Project.objects.create(titre='P', description='d', stack='Django')
            capture = ProjectImage.objects.create(project=project, alt='Écran',
                                                  image=SimpleUploadedFile('ecran.png', self._png()))
            self.assertEqual((capture.largeur, capture.hauteur), (4, 3))
            with mock.patch('requests.get') as download:  # réenregistrer ne retélécharge pas l'image
                capture.alt = 'Écran principal'
                capture.save()
                download.assert_not_called()
        self.assertEqual(os.listdir(self.media_root), [])

    def test_deploy_check_requires_cloudinary(self):
        from django.core.checks import run_checks
        with override_settings(DEBUG=False, USE_CLOUDINARY=False):
            ids = [e.id for e in run_checks(include_deployment_checks=True)]
            self.assertIn('core.E001', ids)
            self.assertNotIn('core.E001', [e.id for e in run_checks()])  # ne bloque pas migrate…
        with override_settings(DEBUG=False, USE_CLOUDINARY=True):
            self.assertNotIn('core.E001', [e.id for e in run_checks(include_deployment_checks=True)])

    def test_credentials_read_from_environment(self):
        import os
        from unittest import mock
        from portfolio.settings import _cloudinary_credentials
        with mock.patch.dict(os.environ, {'CLOUDINARY_URL': 'cloudinary://123456:s%2Fecret@mon-cloud'}):
            self.assertEqual(_cloudinary_credentials(),
                             {'CLOUD_NAME': 'mon-cloud', 'API_KEY': '123456', 'API_SECRET': 's/ecret'})
        env = {'CLOUDINARY_URL': '', 'CLOUDINARY_CLOUD_NAME': 'c', 'CLOUDINARY_API_KEY': 'k', 'CLOUDINARY_API_SECRET': 's'}
        with mock.patch.dict(os.environ, env):
            self.assertEqual(_cloudinary_credentials(), {'CLOUD_NAME': 'c', 'API_KEY': 'k', 'API_SECRET': 's'})


def _pdf(size=2048):
    from django.core.files.uploadedfile import SimpleUploadedFile
    return SimpleUploadedFile('mon-cv.pdf', b'%PDF-1.7\n' + b'0' * size, content_type='application/pdf')


@override_settings(**TEST_SETTINGS, ALLOWED_HOSTS=['*'])
class CVTests(TestCase):
    def setUp(self):
        from django.core.cache import cache
        cache.clear()  # /sitemap.xml est mis en cache
        call_command('seed_demo', verbosity=0)
        self.config = SiteConfig.objects.get(pk=1)

    def _cv_links(self, html):
        import re
        return re.findall(r'<a [^>]*href="/(?:fr|en)/cv/"[^>]*>', html)

    def test_no_cv_no_buttons(self):
        html = self.client.get('/fr/').content.decode()
        self.assertEqual(self._cv_links(html), [])
        self.assertEqual(self.client.get('/fr/cv/').status_code, 404)
        self.assertNotIn('/cv/', self.client.get('/sitemap.xml').content.decode())

    def test_buttons_menu_hero_availability_footer(self):
        self.config.cv_fr = _pdf(245 * 1024)
        self.config.save()
        html = self.client.get('/fr/').content.decode()
        links = self._cv_links(html)
        self.assertEqual(len(links), 3)  # menu, carte Disponibilité, footer (plus dans le hero)
        for link in links:
            self.assertIn('download="CV-Innocent-ATCHA-FR.pdf"', link)
            self.assertIn('aria-label="Télécharger le CV d\'Innocent ATCHA (PDF, 245 Ko)"', link)
        self.assertIn('btn--cv', links[0])
        self.assertNotIn('/fr/cv/', html.split('hero__ctas')[1].split('class="stats')[0])  # rien entre boutons et chiffres
        self.assertNotIn('hero__cv', html)
        self.assertIn('Télécharger mon CV <span class="site-footer__meta">(PDF, 245 Ko)</span>', html)
        self.assertIn('Mon CV', html.split('id="about"')[1])
        # Aussi sur les pages projet (menu et footer).
        project = next(p for p in Project.objects.filter(visible=True) if p.has_page)
        self.assertEqual(len(self._cv_links(self.client.get(project.get_absolute_url()).content.decode())), 2)

    def test_upload_sets_date_and_size(self):
        self.assertIsNone(self.config.cv_updated_at)
        self.config.cv_fr = _pdf(1000)
        self.config.save()
        first = self.config.cv_updated_at
        self.assertIsNotNone(first)
        self.assertEqual(self.config.cv_fr_taille, 1009)
        self.config.titre = 'Autre titre'  # simple modification : la date ne bouge pas
        self.config.save()
        self.assertEqual(self.config.cv_updated_at, first)
        self.config.cv_en = _pdf(10)
        self.config.save()
        self.assertGreater(self.config.cv_updated_at, first)

    def test_validation_pdf_only_5mb(self):
        from django.core.exceptions import ValidationError
        from django.core.files.uploadedfile import SimpleUploadedFile
        from .models import validate_cv_pdf
        validate_cv_pdf(_pdf())
        for bad in (SimpleUploadedFile('cv.docx', b'PK...'),
                    SimpleUploadedFile('cv.pdf', b'<html>pas un pdf</html>'),
                    _pdf(5 * 1024 * 1024 + 1)):
            with self.assertRaises(ValidationError):
                validate_cv_pdf(bad)

    def test_admin_upload(self):
        from django.contrib.auth.models import User
        User.objects.create_superuser('admin', 'a@example.com', 'x')
        self.client.login(username='admin', password='x')
        url = '/admin/core/siteconfig/1/change/'
        form = self.client.get(url).context['adminform'].form
        data = {k: v for k, v in form.initial.items() if v is not None and k not in ('photo', 'og_image_fr', 'og_image_en', 'cv_fr', 'cv_en')}
        data.update({k: ('on' if v else '') for k, v in data.items() if isinstance(v, bool)})
        data = {k: v for k, v in data.items() if v != ''}
        refused = self.client.post(url, {**data, 'cv_fr': SimpleUploadedFile_('cv.txt', b'texte')})
        self.assertContains(refused, 'Le CV doit être un fichier PDF')
        response = self.client.post(url, {**data, 'cv_fr': _pdf(300)})
        self.assertEqual(response.status_code, 302, getattr(response, 'context', None) and response.context['adminform'].form.errors)
        config = SiteConfig.objects.get(pk=1)
        self.assertTrue(config.cv_fr.name.startswith('cv/'))
        self.assertIsNotNone(config.cv_updated_at)
        self.assertContains(self.client.get(url), 'CV-Innocent-ATCHA-FR.pdf')

    def test_language_choice_and_fallback(self):
        from django.utils import translation
        self.config.cv_fr = _pdf()
        self.config.save()
        self.assertEqual(self.config.cv_download('en')['lang'], 'fr')  # pas de version anglaise
        self.config.cv_en = _pdf()
        self.config.save()
        self.assertEqual(self.config.cv_download('en')['filename'], 'CV-Innocent-ATCHA-EN.pdf')
        with translation.override('en'):  # langue active du site
            self.assertEqual(self.config.cv_download()['lang'], 'en')
        with translation.override('fr'):
            self.assertEqual(self.config.cv_download()['lang'], 'fr')

    def test_cv_url_downloads_and_counts(self):
        from .models import CVDownload
        self.config.cv_fr = _pdf()
        self.config.cv_en = _pdf()
        self.config.save()
        r = self.client.get('/fr/cv/', HTTP_REFERER='https://exemple.com/projets/x/?utm=perso#top')
        self.assertEqual(r['Content-Disposition'], 'attachment; filename="CV-Innocent-ATCHA-FR.pdf"')
        r = self.client.get('/en/cv/')
        self.assertEqual(r['Content-Disposition'], 'attachment; filename="CV-Innocent-ATCHA-EN.pdf"')
        self.client.get('/fr/cv/', HTTP_USER_AGENT='Googlebot/2.1')  # robots : non comptés
        self.assertEqual(list(CVDownload.objects.order_by('date').values_list('langue', 'referent')),
                         [('fr', 'exemple.com/projets/x/'), ('en', '')])
        self.assertIn('/fr/cv/</loc>', self.client.get('/sitemap.xml').content.decode())

    def test_cv_url_redirects_to_cloudinary_attachment(self):
        from unittest import mock
        self.config.cv_fr = _pdf()
        self.config.save()
        url = 'https://res.cloudinary.com/demo/raw/upload/v1/media/cv/mon-cv_ab12.pdf'
        with mock.patch('django.db.models.fields.files.FieldFile.url', new_callable=mock.PropertyMock, return_value=url):
            r = self.client.get('/fr/cv/')
        self.assertEqual(r.status_code, 302)
        self.assertEqual(r['Location'], 'https://res.cloudinary.com/demo/raw/upload/'
                                        'fl_attachment:CV-Innocent-ATCHA-FR/v1/media/cv/mon-cv_ab12.pdf')


def SimpleUploadedFile_(name, data):
    from django.core.files.uploadedfile import SimpleUploadedFile
    return SimpleUploadedFile(name, data)



@override_settings(**TEST_SETTINGS, ALLOWED_HOSTS=['*'])
class I18nTests(TestCase):
    """Site bilingue : /fr/ et /en/, sélecteur de langue, repli sur le français, SEO."""

    def setUp(self):
        from django.core.cache import cache
        cache.clear()
        call_command('seed_demo', verbosity=0)
        self.config = SiteConfig.objects.get(pk=1)
        self.project = Project.objects.get(slug='plateforme-e-commerce-b2b')

    def test_root_redirects_by_cookie_then_browser_language(self):
        self.assertRedirects(self.client.get('/'), '/fr/', fetch_redirect_response=False)
        r = self.client.get('/', HTTP_ACCEPT_LANGUAGE='en-US,en;q=0.9')
        self.assertRedirects(r, '/en/', fetch_redirect_response=False)
        self.client.cookies['django_language'] = 'fr'  # choix mémorisé > navigateur
        r = self.client.get('/', HTTP_ACCEPT_LANGUAGE='en-US,en;q=0.9')
        self.assertRedirects(r, '/fr/', fetch_redirect_response=False)
        # Anciennes adresses sans préfixe : redirigées aussi.
        r = self.client.get('/projets/plateforme-e-commerce-b2b/')
        self.assertRedirects(r, '/fr/projets/plateforme-e-commerce-b2b/', fetch_redirect_response=False)
        # Admin, robots.txt et sitemap.xml restent sans préfixe.
        for url in ('/robots.txt', '/sitemap.xml'):
            self.assertEqual(self.client.get(url).status_code, 200)
        self.assertEqual(self.client.get('/admin/login/').status_code, 200)

    def test_language_cookie_remembered(self):
        r = self.client.get('/en/')
        self.assertEqual(r.cookies['django_language'].value, 'en')
        self.assertFalse(self.client.get('/en/').cookies.get('django_language'))  # inchangé : pas renvoyé

    def test_fixed_texts_translated(self):
        fr = self.client.get('/fr/').content.decode()
        en = self.client.get('/en/').content.decode()
        self.assertIn('<html lang="fr">', fr)
        self.assertIn('<html lang="en">', en)
        for text in ('>About<', '>Process<', '>Reviews<', 'Skip to content', 'Send message', 'Back to top'):
            self.assertIn(text, en)
        nav_en = en.split('class="site-nav"')[1].split('</ul>')[0]
        self.assertIn('>About<', nav_en)
        self.assertNotIn('À propos', nav_en)
        for text in ('Aller au contenu', 'Envoyer le message'):
            self.assertIn(text, fr)
            self.assertNotIn(text, en)

    def test_language_switcher_same_page(self):
        import re
        html = self.client.get('/fr/projets/plateforme-e-commerce-b2b/').content.decode()
        switch = html.split('class="lang-switch"')[1].split('</nav>')[0]
        links = re.findall(r'<a [^>]*>', switch)
        self.assertEqual(len(links), 2)
        self.assertIn('href="/fr/projets/plateforme-e-commerce-b2b/" hreflang="fr" lang="fr" data-lang-link aria-current="true"', links[0])
        self.assertIn('href="/en/projects/plateforme-e-commerce-b2b/" hreflang="en" lang="en" data-lang-link', links[1])
        self.assertNotIn('aria-current', links[1])
        self.assertEqual(self.client.get('/en/projects/plateforme-e-commerce-b2b/').status_code, 200)
        # Paramètres conservés (?service=…)
        html = self.client.get('/fr/?service=Applications%20m%C3%A9tier').content.decode()
        self.assertIn('href="/en/?service=Applications%20m%C3%A9tier"', html)

    def test_admin_content_with_french_fallback(self):
        self.config.hero_titre_en = 'I turn your ideas into *web products*.'
        self.config.save()
        en = self.client.get('/en/').content.decode()
        self.assertIn('I turn your ideas into <em>web products</em>.', en)
        self.assertIn(self.config.dispo_titre_fr, en)  # pas d'anglais : la version française s'affiche
        # Vide dans les deux langues : élément masqué, jamais la valeur par défaut du modèle.
        SiteConfig.objects.filter(pk=1).update(bio_fr='', bio_en=None)
        self.assertNotIn('Passionné par le développement web', self.client.get('/en/').content.decode())

    def test_project_service_and_review_in_english(self):
        self.project.titre_en = 'B2B e-commerce platform'
        self.project.save()
        en = self.client.get('/en/projects/plateforme-e-commerce-b2b/').content.decode()
        self.assertIn('<title>B2B e-commerce platform', en)
        # Lien « En discuter » avec le titre anglais d'un service : accepté.
        service = Service.objects.get(titre_fr='Applications métier')
        service.titre_en = 'Business applications'
        service.save()
        html = self._contact('/en/?service=Business%20applications')
        self.assertIn('name="sujet" value="Business applications"', html)

    def _contact(self, url):
        return self.client.get(url).content.decode().split('id="contact"')[1].split('</section>')[0]

    def test_budget_ranges_translated_with_fallback(self):
        from .models import BudgetRange
        BudgetRange.objects.filter(libelle_fr='Moins de 1 000 €').update(libelle_en='Under €1,000')
        contact = self._contact('/en/')
        self.assertIn('>Under €1,000<', contact)
        self.assertIn('>1 000 – 3 000 €<', contact)  # pas d'anglais : français
        self.assertIn('>Select a range<', contact)

    def test_contact_messages_in_english(self):
        r = self.client.post('/en/contact/', {'nom': 'Ada', 'email': 'ada@example.com', 'message': 'court'},
                             HTTP_ACCEPT='application/json')
        self.assertEqual(r.json()['error'], 'Please correct the highlighted fields.')
        self.assertIn('at least 10 characters', r.json()['errors']['message'][0])

    def test_seo_head_and_json_ld_per_language(self):
        head = self.client.get('/en/').content.decode().split('</head>')[0]
        self.assertIn('<link rel="canonical" href="http://testserver/en/">', head)
        self.assertIn('<link rel="alternate" hreflang="fr" href="http://testserver/fr/">', head)
        self.assertIn('<link rel="alternate" hreflang="x-default" href="http://testserver/fr/">', head)
        self.assertIn('<meta property="og:locale" content="en_US">', head)
        self.assertIn('"inLanguage": "en"', head)
        self.assertIn('"@id": "http://testserver/fr/#person"', head)  # même entité dans les deux langues
        self.assertIn('<meta property="og:locale" content="fr_FR">', self.client.get('/fr/').content.decode())

    def test_review_dates_in_each_language(self):
        import datetime
        from django.utils import translation
        from .templatetags.site_extras import date_long
        d = datetime.date(2025, 8, 1)
        with translation.override('fr'):
            self.assertEqual(date_long(d), '1er août 2025')
            self.assertEqual(date_long(datetime.date(2025, 8, 12)), '12 août 2025')
        with translation.override('en'):
            self.assertEqual(date_long(d), 'August 1, 2025')

    def test_cv_per_language(self):
        self.config.cv_fr = _pdf(240 * 1024)
        self.config.save()
        en = self.client.get('/en/').content.decode()
        self.assertIn('href="/en/cv/"', en)
        self.assertIn('Download my resume <span class="site-footer__meta">(PDF, 240 KB)</span>', en)
        self.assertIn('aria-label="Download Innocent ATCHA’s resume (PDF, 240 KB)"', en)
        self.assertIn('Télécharger mon CV <span class="site-footer__meta">(PDF, 240 Ko)</span>',
                      self.client.get('/fr/').content.decode())
        r = self.client.get('/en/cv/')  # pas de version anglaise : la française
        self.assertEqual(r['Content-Disposition'], 'attachment; filename="CV-Innocent-ATCHA-FR.pdf"')
        self.client.cookies['django_language'] = 'en'
        self.assertRedirects(self.client.get('/cv/'), '/en/cv/', fetch_redirect_response=False)
        sitemap = self.client.get('/sitemap.xml').content.decode()
        self.assertIn('<loc>http://testserver/en/cv/</loc>', sitemap)

    def test_compiled_catalog_is_committed(self):
        from pathlib import Path
        from django.conf import settings
        from django.utils import translation
        mo = Path(settings.BASE_DIR) / 'locale' / 'en' / 'LC_MESSAGES' / 'django.mo'
        self.assertTrue(mo.exists())
        po = mo.with_suffix('.po')
        self.assertGreaterEqual(mo.stat().st_mtime, po.stat().st_mtime - 1, 'django.mo plus ancien que django.po : compilemessages')
        with translation.override('en'):
            self.assertEqual(translation.gettext('Projets'), 'Projects')

    def test_fill_english_shows_then_applies_without_overwriting(self):
        from io import StringIO
        self.config.cta_nav_en = 'Hire me'  # déjà traduit : jamais écrasé
        self.config.save()
        out = StringIO()
        call_command('fill_english', stdout=out)
        self.assertIn('Rien n’a été enregistré', out.getvalue())
        self.assertIn('EN  Ready for your next project.', out.getvalue())
        self.config.refresh_from_db()
        self.assertIsNone(self.config.dispo_titre_en)
        call_command('fill_english', '--apply', stdout=StringIO())
        self.config.refresh_from_db()
        self.assertEqual(self.config.dispo_titre_en, 'Ready for your next project.')
        self.assertEqual(self.config.cta_nav_en, 'Hire me')
        self.assertEqual(Service.objects.get(titre_fr='Applications métier').titre_en, 'Business applications')

    def test_admin_stays_french_after_visiting_english_site(self):
        from django.contrib.auth.models import User
        from django.utils import translation
        self.client.force_login(User.objects.create_superuser('admin', 'a@example.invalid', 'pw-test-123'))
        self.client.get('/en/')  # cookie django_language=en
        html = self.client.get('/admin/core/siteconfig/1/change/').content.decode()
        self.assertIn('Modification de Configuration du site', html)
        self.assertIn('name="hero_titre_fr"', html)
        self.assertIn('name="hero_titre_en"', html)
        with translation.override('en'):  # slug toujours tiré du titre français
            p = Project.objects.create(titre_fr='Outil de facturation', titre_en='Invoicing tool',
                                       description='x', stack='Django')
        self.assertEqual(p.slug, 'outil-de-facturation')

    def test_review_typography_per_language(self):
        fr = self.client.get('/fr/').content.decode()
        en = self.client.get('/en/').content.decode()
        self.assertIn('<blockquote class="review__text">«&nbsp;', fr)
        self.assertIn('<blockquote class="review__text">“', en)
        notes = [t.note for t in Testimonial.objects.filter(visible=True)]
        moyenne = round(sum(notes) / len(notes), 1)
        self.assertIn(f'<em>{moyenne}</em> average rating'.replace(',', '.'), en)
        self.assertIn(f'<em>{str(moyenne).replace(".", ",")}</em> de moyenne', fr)


# ── Envoi direct navigateur → Cloudinary (admin) ──────────────────────
DU_SETTINGS = dict(
    SECURE_SSL_REDIRECT=False, STORAGES=PROD_STORAGES, USE_CLOUDINARY=True,
    CLOUDINARY_STORAGE={'CLOUD_NAME': 'demo-test', 'API_KEY': '123456', 'API_SECRET': 'secret-de-test'},
)
MB = 1024 * 1024


def _form_data(html, form_id):
    """Valeurs envoyées par le formulaire `form_id` de la page, comme le ferait le navigateur."""
    from html.parser import HTMLParser

    class P(HTMLParser):
        def __init__(self):
            super().__init__()
            self.inside, self.data, self.select, self.textarea = False, [], None, None

        def handle_starttag(self, tag, attrs):
            a = dict(attrs)
            if tag == 'form' and a.get('id') == form_id:
                self.inside = True
            if not self.inside:
                return
            name = a.get('name')
            if tag == 'input' and name and a.get('type') not in ('submit', 'file', 'button'):
                if a.get('type') in ('checkbox', 'radio') and 'checked' not in a:
                    return
                self.data.append((name, a.get('value', 'on' if a.get('type') == 'checkbox' else '')))
            elif tag == 'select' and name:
                self.select = [name, None, None]
            elif tag == 'option' and self.select:
                if self.select[2] is None:
                    self.select[2] = a.get('value', '')
                if 'selected' in a:
                    self.select[1] = a.get('value', '')
            elif tag == 'textarea' and name:
                self.textarea = [name, '']

        def handle_endtag(self, tag):
            if tag == 'form':
                self.inside = False
            elif tag == 'select' and self.select:
                if 'multiple' not in self.select[0]:
                    value = self.select[1] if self.select[1] is not None else (self.select[2] or '')
                    if self.select[1] is not None or value:
                        self.data.append((self.select[0], value))
                self.select = None
            elif tag == 'textarea' and self.textarea:
                self.data.append(tuple(self.textarea))
                self.textarea = None

        def handle_data(self, data):
            if self.textarea is not None:
                self.textarea[1] += data

    p = P()
    p.feed(html)
    return dict(p.data)


@override_settings(**DU_SETTINGS)
class DirectUploadTests(TestCase):
    """Fichiers de l'admin : envoyés par le navigateur directement à Cloudinary (limite Vercel 4,5 Mo)."""

    def setUp(self):
        import cloudinary
        from django.contrib.auth.models import User
        from unittest import mock
        call_command('seed_demo', verbosity=0)
        previous = cloudinary.config().__dict__.copy()
        cloudinary.config(cloud_name='demo-test', api_key='123456', api_secret='secret-de-test')
        self.addCleanup(lambda: cloudinary.config(**{k: previous.get(k) for k in ('cloud_name', 'api_key', 'api_secret')}))
        self.admin = User.objects.create_superuser('admin', 'a@example.invalid', 'pw-test-123')
        self.client.force_login(self.admin)
        # Aucun envoi serveur → Cloudinary ne doit avoir lieu.
        patcher = mock.patch('cloudinary.uploader.upload', side_effect=AssertionError('envoi serveur interdit'))
        patcher.start()
        self.addCleanup(patcher.stop)

    def _sign(self, field, filename, size, client=None):
        return (client or self.client).post('/admin/direct-upload/sign/',
                                            {'field': field, 'filename': filename, 'size': size})

    def _verify(self, field, public_id, resource, head=b'%PDF-1.7\n'):
        from unittest import mock
        with mock.patch('cloudinary.api.resource', return_value=resource) as res, \
                mock.patch('core.direct_upload._fetch_head', return_value=head), \
                mock.patch('cloudinary.uploader.destroy') as destroy:
            response = self.client.post('/admin/direct-upload/verify/', {'field': field, 'public_id': public_id})
        return response, res, destroy

    def _token(self, field, public_id, **resource):
        resource.setdefault('bytes', 300 * 1024)
        resource.setdefault('secure_url', f'https://res.cloudinary.com/demo-test/raw/upload/v1/{public_id}')
        response, _, _ = self._verify(field, public_id, resource)
        self.assertEqual(response.status_code, 200, response.content)
        return response.json()['token']

    # ── Signature ──
    def test_sign_requires_staff(self):
        from django.test import Client
        response = self._sign('core.siteconfig.cv_fr', 'cv.pdf', 1000, client=Client())
        self.assertEqual(response.status_code, 403)
        self.assertNotIn('signature', response.content.decode())

    def test_sign_returns_signed_params_without_secret(self):
        import cloudinary.utils
        response = self._sign('core.siteconfig.cv_fr', 'Mon CV 2026.pdf', 3 * MB)
        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body['url'], 'https://api.cloudinary.com/v1_1/demo-test/raw/upload')
        fields = body['fields']
        self.assertNotIn('secret-de-test', response.content.decode())
        self.assertEqual(fields['folder'], 'media/cv')
        self.assertRegex(fields['public_id'], r'^mon-cv-2026_[0-9a-f]{8}\.pdf$')
        self.assertEqual(fields['api_key'], '123456')
        signed = {k: v for k, v in fields.items() if k not in ('signature', 'api_key')}
        self.assertEqual(fields['signature'], cloudinary.utils.api_sign_request(signed, 'secret-de-test'))

        image = self._sign('core.testimonial.photo', 'photo.JPG', 6 * MB).json()
        self.assertTrue(image['url'].endswith('/image/upload'))
        self.assertEqual(image['fields']['folder'], 'media/testimonials')
        self.assertIn('q_auto', image['fields']['transformation'])
        self.assertIn('jpg', image['fields']['allowed_formats'])

    def test_sign_rejects_wrong_type_and_size(self):
        cases = [
            ('core.siteconfig.cv_fr', 'cv.docx', 1000, 'PDF'),
            ('core.siteconfig.cv_en', 'cv.pdf', 5 * MB + 1, 'trop lourd'),
            ('core.siteconfig.photo', 'photo.pdf', 1000, 'image'),
            ('core.project.image', 'capture.png', 8 * MB + 1, 'trop lourd'),
            ('core.siteconfig.nom_complet', 'x.pdf', 10, 'inconnu'),
        ]
        for field, name, size, message in cases:
            response = self._sign(field, name, size)
            self.assertEqual(response.status_code, 400, (field, name))
            self.assertIn(message, response.json()['error'])
        self.assertEqual(self._sign('core.project.image', 'capture.png', 8 * MB).status_code, 200)

    # ── Vérification après envoi ──
    def test_verify_accepts_pdf_and_refuses_bad_files(self):
        ok, res, destroy = self._verify('core.siteconfig.cv_fr', 'media/cv/cv_ab12cd34.pdf',
                                        {'bytes': 3 * MB, 'secure_url': 'https://res.cloudinary.com/x.pdf'})
        self.assertEqual(ok.status_code, 200)
        self.assertEqual(ok.json()['size'], '3,0 Mo')
        res.assert_called_once()
        self.assertEqual(res.call_args.kwargs['resource_type'], 'raw')
        destroy.assert_not_called()

        too_big, _, destroy = self._verify('core.siteconfig.cv_fr', 'media/cv/cv.pdf', {'bytes': 6 * MB, 'secure_url': 'u'})
        self.assertEqual(too_big.status_code, 400)
        self.assertIn('Fichier trop lourd : 6,0 Mo, 5 Mo maximum.', too_big.json()['error'])
        destroy.assert_called_once()  # le fichier refusé est supprimé de Cloudinary

        fake, _, destroy = self._verify('core.siteconfig.cv_fr', 'media/cv/cv.pdf', {'bytes': 100, 'secure_url': 'u'},
                                        head=b'<html>')
        self.assertIn('pas un PDF valide', fake.json()['error'])
        destroy.assert_called_once()

        outside, res, _ = self._verify('core.siteconfig.cv_fr', 'media/autre/cv.pdf', {'bytes': 1})
        self.assertEqual(outside.status_code, 400)
        res.assert_not_called()

        image, _, destroy = self._verify('core.siteconfig.photo', 'media/profile/p_1', {'bytes': 9 * MB, 'format': 'jpg'})
        self.assertIn('8 Mo maximum', image.json()['error'])
        destroy.assert_called_once()

    # ── Formulaire de l'admin ──
    def test_admin_form_has_no_file_input_and_is_not_multipart(self):
        html = self.client.get('/admin/core/siteconfig/1/change/').content.decode()
        self.assertNotIn('enctype="multipart/form-data"', html)
        self.assertEqual(html.count('class="du" data-du'), 5)  # photo, CV FR, CV EN, image de partage FR, EN
        import re
        for tag in re.findall(r'<input[^>]*type="file"[^>]*>', html):
            self.assertNotIn('name=', tag)  # le fichier ne part jamais avec le formulaire
        self.assertIn('admin/js/direct-upload.js', html)
        self.assertNotIn('Aperçu photo', html)  # aperçu intégré au widget

    def test_save_two_cvs_and_image_without_server_upload(self):
        page = self.client.get('/admin/core/siteconfig/1/change/').content.decode()
        data = _form_data(page, 'siteconfig_form')
        data['cv_fr'] = self._token('core.siteconfig.cv_fr', 'media/cv/cv-fr_11111111.pdf', bytes=3 * MB)
        data['cv_en'] = self._token('core.siteconfig.cv_en', 'media/cv/cv-en_22222222.pdf', bytes=2 * MB)
        data['photo'] = self._token('core.siteconfig.photo', 'media/profile/moi_33333333',
                                    bytes=6 * MB, format='jpg', width=2400, height=2400)
        data['og_image_en'] = self._token('core.siteconfig.og_image_en', 'media/seo/share-en_44444444',
                                          bytes=1 * MB, format='png', width=1200, height=630)
        response = self.client.post('/admin/core/siteconfig/1/change/', data)
        self.assertEqual(response.status_code, 302, response.content.decode()[:3000])
        config = SiteConfig.objects.get(pk=1)
        self.assertEqual(config.og_image_en.name, 'media/seo/share-en_44444444')
        self.assertEqual(config.cv_fr.name, 'media/cv/cv-fr_11111111.pdf')
        self.assertEqual(config.cv_en.name, 'media/cv/cv-en_22222222.pdf')
        self.assertEqual(config.photo.name, 'media/profile/moi_33333333')
        self.assertEqual((config.cv_fr_taille, config.cv_en_taille), (3 * MB, 2 * MB))
        self.assertIsNotNone(config.cv_updated_at)
        self.assertTrue(config.cv_fr.url.startswith('https://res.cloudinary.com/demo-test/raw/upload/'))
        self.assertTrue(config.photo.url.startswith('https://res.cloudinary.com/demo-test/image/upload/'))

        # Simple modification de texte : fichiers, taille et date inchangés, aucun appel réseau.
        updated = config.cv_updated_at
        data = _form_data(self.client.get('/admin/core/siteconfig/1/change/').content.decode(), 'siteconfig_form')
        data['nom_court'] = 'Inno'
        self.assertEqual(self.client.post('/admin/core/siteconfig/1/change/', data).status_code, 302)
        config.refresh_from_db()
        self.assertEqual((config.cv_fr.name, config.cv_fr_taille, config.cv_updated_at),
                         ('media/cv/cv-fr_11111111.pdf', 3 * MB, updated))

        # « Supprimer »
        data['cv_en__clear'] = '1'
        self.assertEqual(self.client.post('/admin/core/siteconfig/1/change/', data).status_code, 302)
        config.refresh_from_db()
        self.assertFalse(config.cv_en)
        self.assertIsNone(config.cv_en_taille)
        self.assertEqual(config.cv_fr.name, 'media/cv/cv-fr_11111111.pdf')

    def test_token_cannot_be_forged_or_reused_on_another_field(self):
        page = self.client.get('/admin/core/siteconfig/1/change/').content.decode()
        data = _form_data(page, 'siteconfig_form')
        data['cv_fr'] = self._token('core.siteconfig.photo', 'media/profile/x', bytes=10, format='png')
        response = self.client.post('/admin/core/siteconfig/1/change/', data)
        self.assertEqual(response.status_code, 200)
        self.assertIn('Envoi expiré ou invalide', response.content.decode())
        data['cv_fr'] = 'media/cv/nimporte-quoi.pdf'
        self.assertIn('Envoi expiré ou invalide',
                      self.client.post('/admin/core/siteconfig/1/change/', data).content.decode())
        self.assertFalse(SiteConfig.objects.get(pk=1).cv_fr)

    def test_project_capture_inline_keeps_dimensions(self):
        from .models import ProjectImage
        project = Project.objects.first()
        url = f'/admin/core/project/{project.pk}/change/'
        data = _form_data(self.client.get(url).content.decode(), 'project_form')
        prefix = 'captures'
        n = int(data[f'{prefix}-TOTAL_FORMS']) - 1  # formulaire vide ajouté (extra = 1)
        data[f'{prefix}-{n}-image'] = self._token('core.projectimage.image', 'media/projects/captures/c_44444444',
                                                   bytes=4 * MB, format='png', width=1600, height=900)
        data[f'{prefix}-{n}-alt_fr'] = 'Tableau de bord'
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, 302, response.content.decode()[:2000])
        capture = ProjectImage.objects.get(image='media/projects/captures/c_44444444')
        self.assertEqual((capture.largeur, capture.hauteur), (1600, 900))

    def test_oversized_request_gets_readable_error(self):
        response = self.client.post('/admin/core/siteconfig/1/change/', {'x': '1'}, CONTENT_LENGTH=str(5 * MB))
        self.assertEqual(response.status_code, 413)
        html = response.content.decode()
        self.assertIn('Envoi trop lourd', html)
        self.assertIn('5,0 Mo', html)
        self.assertEqual(SiteConfig.objects.get(pk=1).nom_court, SiteConfig.objects.get(pk=1).nom_court)

    @override_settings(USE_CLOUDINARY=False, STORAGES={
        'default': {'BACKEND': 'django.core.files.storage.InMemoryStorage'},
        'raw': {'BACKEND': 'django.core.files.storage.InMemoryStorage'},
        'staticfiles': {'BACKEND': 'django.contrib.staticfiles.storage.StaticFilesStorage'},
    })
    def test_without_cloudinary_classic_file_field(self):
        html = self.client.get('/admin/core/siteconfig/1/change/').content.decode()
        self.assertIn('enctype="multipart/form-data"', html)
        self.assertNotIn('class="du" data-du', html)
        self.assertEqual(self._sign('core.siteconfig.cv_fr', 'cv.pdf', 10).status_code, 503)


class LangSwitchTests(TestCase):
    """Sélecteur FR | EN : visible dans la barre (hors menu burger), une seule fois."""

    def setUp(self):
        call_command('seed_demo', verbosity=0)

    def test_switch_outside_burger_menu(self):
        import re
        html = self.client.get('/en/').content.decode()
        self.assertEqual(html.count('class="lang-switch"'), 1)
        header = html.split('<header class="site-header">')[1]
        self.assertLess(header.index('class="lang-switch"'), header.index('id="site-menu"'))
        links = re.findall(r'<a [^>]*data-lang-link[^>]*>', header)
        self.assertEqual(len(links), 2)
        self.assertIn('href="/fr/" hreflang="fr" lang="fr"', links[0])
        self.assertIn('aria-current="true"', links[1])
        self.assertNotIn('Sélecteur', html)  # commentaire de gabarit non affiché


# ── HTTPS, en-têtes de sécurité, CSP ─────────────────────────────────
PROD_SECURITY = dict(SECURE_SSL_REDIRECT=True, SECURE_HSTS_SECONDS=3600, SECURE_HSTS_INCLUDE_SUBDOMAINS=False,
                     SECURE_HSTS_PRELOAD=False, SESSION_COOKIE_SECURE=True, CSRF_COOKIE_SECURE=True,
                     ALLOWED_HOSTS=['*'])


@override_settings(**{**TEST_SETTINGS, **PROD_SECURITY})
class SecurityHeadersTests(TestCase):
    def setUp(self):
        call_command('seed_demo', verbosity=0)

    def test_http_redirects_to_https(self):
        response = self.client.get('/fr/', HTTP_X_FORWARDED_PROTO='http')
        self.assertEqual(response.status_code, 301)
        self.assertEqual(response['Location'], 'https://testserver/fr/')
        # Sans en-tête du tout (requête directe) : redirigée aussi.
        self.assertEqual(self.client.get('/fr/').status_code, 301)

    def test_https_behind_vercel_proxy(self):
        response = self.client.get('/fr/', HTTP_X_FORWARDED_PROTO='https')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Strict-Transport-Security'], 'max-age=3600')
        self.assertEqual(response['X-Content-Type-Options'], 'nosniff')
        self.assertEqual(response['Referrer-Policy'], 'strict-origin-when-cross-origin')
        self.assertEqual(response['X-Frame-Options'], 'DENY')

    def test_cookies_are_secure(self):
        response = self.client.get('/fr/', HTTP_X_FORWARDED_PROTO='https')
        self.assertTrue(response.cookies['csrftoken']['secure'])

    def test_site_csp_with_nonce(self):
        import re
        response = self.client.get('/en/', HTTP_X_FORWARDED_PROTO='https')
        csp = response['Content-Security-Policy']
        nonce = re.search(r"'nonce-([^']+)'", csp).group(1)
        html = response.content.decode()
        self.assertIn(f'<script nonce="{nonce}">', html)
        for directive in ("default-src 'self'", "style-src 'self'", "object-src 'none'", "frame-ancestors 'none'",
                          'img-src \'self\' data: https://res.cloudinary.com', 'upgrade-insecure-requests'):
            self.assertIn(directive, csp)
        self.assertNotIn('unsafe-inline', csp)
        self.assertNotIn('unsafe-eval', csp)
        # Nonce différent à chaque requête.
        other = self.client.get('/en/', HTTP_X_FORWARDED_PROTO='https')['Content-Security-Policy']
        self.assertNotEqual(re.search(r"'nonce-([^']+)'", other).group(1), nonce)

    def test_every_inline_script_is_allowed_by_csp(self):
        import re
        for url in ('/fr/', '/en/', '/fr/confidentialite/', '/en/terms/', '/fr/projets/plateforme-e-commerce-b2b/'):
            response = self.client.get(url, HTTP_X_FORWARDED_PROTO='https')
            nonce = re.search(r"'nonce-([^']+)'", response['Content-Security-Policy']).group(1)
            for tag in re.findall(r'<script\b[^>]*>', response.content.decode()):
                ok = ('src="/static/' in tag or f'nonce="{nonce}"' in tag or 'application/ld+json' in tag)
                self.assertTrue(ok, f'{url} : script non autorisé par la CSP : {tag}')
            self.assertNotRegex(response.content.decode(), r'\sstyle="', f'{url} : style en ligne bloqué par la CSP')

    def test_admin_policy_allows_same_origin_frames(self):
        from django.contrib.auth.models import User
        self.client.force_login(User.objects.create_superuser('admin', 'a@example.com', 'x'))
        response = self.client.get('/admin/core/project/', HTTP_X_FORWARDED_PROTO='https')
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['X-Frame-Options'], 'SAMEORIGIN')
        csp = response['Content-Security-Policy']
        self.assertIn("frame-ancestors 'self'", csp)
        self.assertIn('connect-src \'self\' https://api.cloudinary.com', csp)
        # Polices Google de admin/css/steep-admin.css.
        self.assertIn('https://fonts.googleapis.com', csp)
        self.assertIn('font-src \'self\' data: https://fonts.gstatic.com', csp)

    def test_report_only_switch(self):
        with self.settings(CSP_REPORT_ONLY=True):
            response = self.client.get('/fr/', HTTP_X_FORWARDED_PROTO='https')
        self.assertIn('Content-Security-Policy-Report-Only', response)
        self.assertNotIn('Content-Security-Policy', response)

    def test_csp_report_endpoint_logs(self):
        import json
        body = json.dumps({'csp-report': {'document-uri': 'https://x/fr/', 'violated-directive': 'script-src',
                                          'blocked-uri': 'https://evil.example'}})
        with self.assertLogs('core.csp', 'WARNING') as logs:
            response = self.client.post('/csp-report/', body, content_type='application/csp-report',
                                        HTTP_X_FORWARDED_PROTO='https')
        self.assertEqual(response.status_code, 204)
        self.assertIn('evil.example', logs.output[0])

    def test_no_secret_in_any_public_page(self):
        secret = 'cle-secrete-de-test-123456'
        with self.settings(SECRET_KEY=secret, CLOUDINARY_STORAGE={'CLOUD_NAME': 'c', 'API_KEY': 'k',
                                                                  'API_SECRET': secret}):
            for url in ('/fr/', '/en/', '/fr/confidentialite/', '/sitemap.xml', '/robots.txt'):
                self.assertNotIn(secret, self.client.get(url, HTTP_X_FORWARDED_PROTO='https').content.decode())


class HttpsLinksTests(TestCase):
    def test_http_links_are_refused(self):
        from django.core.exceptions import ValidationError
        # Enregistré : http:// converti en https://. Non enregistré : refusé par la validation.
        config = SiteConfig.objects.create(whatsapp='http://wa.me/22900000000', linkedin='http://linkedin.com/in/x')
        self.assertEqual(SiteConfig.objects.values_list('linkedin', flat=True).get(), 'https://linkedin.com/in/x')
        config.linkedin = 'http://linkedin.com/in/x'
        with self.assertRaises(ValidationError) as ctx:
            config.full_clean()
        self.assertIn('linkedin', ctx.exception.message_dict)
        config.whatsapp = 'https://wa.me/22900000000'
        config.linkedin = 'https://linkedin.com/in/x'
        config.full_clean()


# ── Pages légales ────────────────────────────────────────────────────
@override_settings(**TEST_SETTINGS, ALLOWED_HOSTS=['*'])
class LegalPagesTests(TestCase):
    def setUp(self):
        call_command('seed_demo', verbosity=0)

    def test_initial_pages_from_migration(self):
        from .models import LegalPage
        self.assertEqual(set(LegalPage.objects.values_list('kind', flat=True)), {'privacy', 'terms', 'legal'})
        privacy = LegalPage.objects.get(kind='privacy')
        self.assertTrue(privacy.a_relire)
        self.assertIn('innocentatcha32@gmail.com', privacy.contenu_fr)
        self.assertIn('csrftoken', privacy.contenu_en)

    def test_pages_in_french_and_english(self):
        cases = [
            ('/fr/confidentialite/', 'fr', 'Politique de confidentialité', 'Qui est responsable de vos données ?'),
            ('/en/privacy/', 'en', 'Privacy policy', 'Who is responsible for your data?'),
            ('/fr/conditions/', 'fr', 'Conditions générales d’utilisation', 'Prestations freelance'),
            ('/en/terms/', 'en', 'Terms of use', 'Freelance services'),
            ('/fr/mentions-legales/', 'fr', 'Mentions légales', 'Vercel Inc.'),
            ('/en/legal-notice/', 'en', 'Legal notice', 'Vercel Inc.'),
        ]
        for url, lang, title, text in cases:
            response = self.client.get(url)
            html = response.content.decode()
            self.assertEqual(response.status_code, 200, url)
            self.assertIn(f'<html lang="{lang}">', html)
            self.assertIn(f'<h1 class="legal__title">{title}</h1>', html)
            self.assertIn(text, html)
            self.assertIn('class="legal__updated"', html)
            self.assertNotIn('relire avant publication', html)  # bandeau réservé à l'admin

    def test_toc_links_to_sections(self):
        html = self.client.get('/fr/confidentialite/').content.decode()
        self.assertIn('<a href="#cookies">Cookies</a>', html)
        self.assertIn('<h2 id="cookies">Cookies</h2>', html)
        self.assertIn('<table>', html)

    def test_hreflang_between_languages(self):
        html = self.client.get('/fr/confidentialite/').content.decode()
        self.assertIn('<link rel="alternate" hreflang="en" href="http://testserver/en/privacy/">', html)
        self.assertIn('<link rel="canonical" href="http://testserver/fr/confidentialite/">', html)
        html = self.client.get('/en/legal-notice/').content.decode()
        self.assertIn('<link rel="alternate" hreflang="fr" href="http://testserver/fr/mentions-legales/">', html)

    def test_unpublished_page_is_404_and_hidden(self):
        from .models import LegalPage
        LegalPage.objects.filter(kind='terms').update(is_published=False)
        self.assertEqual(self.client.get('/fr/conditions/').status_code, 404)
        html = self.client.get('/fr/').content.decode()
        self.assertNotIn('href="/fr/conditions/"', html)
        self.assertIn('href="/fr/confidentialite/"', html)

    def test_footer_and_contact_form_links(self):
        html = self.client.get('/fr/').content.decode()
        footer = html.split('<footer')[1]
        for href, label in (('/fr/confidentialite/', 'Confidentialité'), ('/fr/conditions/', 'Conditions'),
                            ('/fr/mentions-legales/', 'Mentions légales')):
            self.assertIn(f'<a href="{href}">{label}</a>', footer)
        self.assertIn('data-consent-open>Gérer les cookies</button>', footer)
        self.assertIn('En envoyant ce formulaire, vous acceptez notre <a href="/fr/confidentialite/">'
                      'politique de confidentialité</a>.', html)
        html = self.client.get('/en/').content.decode()
        self.assertIn('<a href="/en/privacy/">Privacy</a>', html)
        self.assertIn('By sending this form, you accept our <a href="/en/privacy/">privacy policy</a>.', html)

    def test_sitemap_lists_legal_pages(self):
        xml = self.client.get('/sitemap.xml').content.decode()
        for path in ('/fr/confidentialite/', '/en/privacy/', '/fr/conditions/', '/en/terms/',
                     '/fr/mentions-legales/', '/en/legal-notice/'):
            self.assertIn(f'http://testserver{path}', xml)

    def test_admin_review_banner(self):
        from django.contrib.auth.models import User
        from .models import LegalPage
        self.client.force_login(User.objects.create_superuser('admin', 'a@example.com', 'x'))
        page = LegalPage.objects.get(kind='privacy')
        html = self.client.get(f'/admin/core/legalpage/{page.pk}/change/').content.decode()
        banner = 'Texte à faire relire avant publication. Décochez'
        self.assertIn(banner, html)
        page.a_relire = False
        page.save()
        html = self.client.get(f'/admin/core/legalpage/{page.pk}/change/').content.decode()
        self.assertNotIn(banner, html)

    def test_markdown_rendering(self):
        from .views import render_markdown
        html, toc = render_markdown('Intro\n\n## Données collectées\n\nLigne 1\nLigne 2\n\n### Sous\n\n## Droits')
        self.assertEqual(toc, [('donnees-collectees', 'Données collectées'), ('droits', 'Droits')])
        self.assertIn('Ligne 1<br>', html)

    def test_old_contact_messages_are_purged(self):
        from datetime import timedelta
        from .views import purge_old_contact_messages
        old = ContactMessage.objects.create(nom='A', email='a@example.com', message='x' * 20)
        ContactMessage.objects.filter(pk=old.pk).update(date=timezone.now() - timedelta(days=3 * 365 + 1))
        recent = ContactMessage.objects.create(nom='B', email='b@example.com', message='y' * 20)
        self.assertEqual(purge_old_contact_messages(), 1)
        self.assertEqual(list(ContactMessage.objects.values_list('pk', flat=True)), [recent.pk])


# ── Consentement aux cookies ─────────────────────────────────────────
@override_settings(**TEST_SETTINGS, ALLOWED_HOSTS=['*'])
class CookieConsentTests(TestCase):
    def setUp(self):
        call_command('seed_demo', verbosity=0)

    def _executable_scripts(self, html):
        import re
        return [t for t in re.findall(r'<script\b[^>]*>', html)
                if 'type="text/plain"' not in t and 'application/ld+json' not in t]

    def test_only_essential_cookies_today(self):
        response = self.client.get('/fr/')
        self.assertEqual(set(response.cookies), {'csrftoken', 'django_language'})
        html = response.content.decode()
        self.assertIn('data-consent-categories=""', html)
        self.assertRegex(html, r'<section class="consent-banner"[^>]* hidden')
        self.assertNotIn('data-consent-category="analytics"', html)
        self.assertNotIn('data-consent-category="marketing"', html)
        self.assertIn('rien à accepter ni à refuser', html)

    def test_no_non_essential_script_before_consent(self):
        # Seuls les scripts du site (statiques) et le script en ligne de base.html s'exécutent.
        html = self.client.get('/en/').content.decode()
        scripts = self._executable_scripts(html)
        self.assertEqual(sum('nonce=' in t for t in scripts), 1, scripts)
        for tag in scripts:
            self.assertTrue('src="/static/js/' in tag or 'nonce=' in tag, tag)
        self.assertIn('src="/static/js/consent.js', html)

    def test_categories_enabled(self):
        with self.settings(COOKIE_CONSENT_CATEGORIES=['analytics']):
            html = self.client.get('/en/').content.decode()
        self.assertIn('data-consent-categories="analytics"', html)
        self.assertIn('data-consent-category="analytics"', html)
        self.assertNotIn('data-consent-category="marketing"', html)  # catégorie vide masquée
        for label in ('Accept all', 'Reject all', 'Customize'):
            self.assertIn(f'>{label}</button>', html)
        self.assertIn('role="dialog" aria-modal="true" aria-labelledby="consent-panel-title"', html)

    def test_declared_script_stays_inert(self):
        from django.template import Context, Template
        html = Template('{% include "core/partials/consent.html" %}').render(Context({
            'consent_categories': ['analytics'], 'consent_max_age_days': 182, 'csp_nonce': 'n'}))
        self.assertEqual(self._executable_scripts(html), [])


@override_settings(**TEST_SETTINGS)
class ProductionAuditTests(TestCase):
    """Audit de production : traductions, avatars, hreflang / JSON-LD, liens, textes alternatifs."""

    def setUp(self):
        call_command('seed_demo', verbosity=0)

    def test_link_normalizers(self):
        from .links import clean_alt, https_url, whatsapp_url
        for raw in ('https://wa.me//+2290162731957', '+229 01 62 73 19 57', '00229 01 62 73 19 57',
                    'wa.me/2290162731957', 'https://api.whatsapp.com/send?phone=2290162731957&text=Bonjour 2'):
            self.assertEqual(whatsapp_url(raw), 'https://wa.me/2290162731957', raw)
        for raw in ('linkedin.com/in/x', 'http://linkedin.com/in/x', '//linkedin.com/in/x', ' https://linkedin.com/in/x '):
            self.assertEqual(https_url(raw), 'https://linkedin.com/in/x', raw)
        self.assertEqual(https_url('javascript:alert(1)'), 'javascript:alert(1)')  # refusé ensuite par la validation
        self.assertEqual(https_url(''), '')
        self.assertEqual(clean_alt('Delivery App. '), 'Delivery App')
        self.assertEqual(clean_alt('En cours…'), 'En cours…')
        self.assertEqual(clean_alt('Suite...'), 'Suite...')

    def test_links_normalized_on_save_and_on_read(self):
        config = SiteConfig.objects.get()
        config.linkedin, config.github, config.whatsapp = 'linkedin.com/in/x', 'http://github.com/x', '+229 01 62 73 19 57'
        config.save()
        row = SiteConfig.objects.values('linkedin', 'github', 'whatsapp').get()
        self.assertEqual(row, {'linkedin': 'https://linkedin.com/in/x', 'github': 'https://github.com/x',
                               'whatsapp': 'https://wa.me/2290162731957'})
        # Valeur ancienne en base, jamais réenregistrée : corrigée à l'affichage.
        SiteConfig.objects.update(whatsapp='https://wa.me//+2290162731957', linkedin='http://linkedin.com/in/x')
        html = self.client.get('/fr/').content.decode()
        self.assertIn('href="https://wa.me/2290162731957"', html)
        self.assertIn('href="https://linkedin.com/in/x"', html)
        self.assertNotIn('wa.me//', html)

    def test_admin_accepts_loose_links(self):
        from django.contrib import admin
        from django.core.exceptions import ValidationError
        model_admin = admin.site._registry[SiteConfig]
        field = lambda name: model_admin.formfield_for_dbfield(SiteConfig._meta.get_field(name), request=None)
        self.assertEqual(field('whatsapp').clean('+229 01 62 73 19 57'), 'https://wa.me/2290162731957')
        self.assertEqual(field('linkedin').clean('linkedin.com/in/x'), 'https://linkedin.com/in/x')
        config = SiteConfig.objects.get()
        config.whatsapp = 'https://exemple.com'
        with self.assertRaises(ValidationError):
            config.full_clean()

    def test_testimonial_avatars(self):
        t = Testimonial.objects.filter(visible=True).first()
        html = self.client.get('/fr/').content.decode()
        self.assertIn(f'<span class="review__avatar review__avatar--initial" aria-hidden="true">{t.initiale}</span>', html)
        Testimonial.objects.filter(pk=t.pk).update(photo='testimonials/fatou.jpg')
        html = self.client.get('/fr/').content.decode()
        avatar = html.split('class="review__avatar"')[1].split('>')[0]
        self.assertIn(f'alt="{t.nom_client}"', avatar)

    def test_project_alt_without_final_period(self):
        p = Project.objects.filter(visible=True).exclude(image='').first() or Project.objects.filter(visible=True).first()
        Project.objects.filter(pk=p.pk).update(image='projects/p.jpg', image_alt_fr='Capture du tableau de bord.')
        self.assertEqual(Project.objects.get(pk=p.pk).alt_text, 'Capture du tableau de bord')
        self.assertIn('alt="Capture du tableau de bord"', self.client.get('/fr/').content.decode())
        p = Project.objects.get(pk=p.pk)
        p.image_alt_en = 'Delivery App.'
        p.save()
        self.assertEqual(Project.objects.filter(pk=p.pk).values_list('image_alt_en', flat=True).get(), 'Delivery App')

    def test_english_fields_filled_by_migration(self):
        import importlib
        from django.apps import apps
        migration = importlib.import_module('core.migrations.0018_whatsapp_link_english_fill')
        SiteConfig.objects.update(avis_surtitre_en='', titre_en='', whatsapp='https://wa.me//+2290162731957')
        migration.fill_english_and_clean(apps, None)
        row = SiteConfig.objects.values('avis_surtitre_en', 'titre_en', 'whatsapp').get()
        self.assertEqual(row['avis_surtitre_en'], 'What clients say')
        from .management.commands._english import ENGLISH
        self.assertEqual(row['titre_en'], ENGLISH[SiteConfig.objects.values_list('titre_fr', flat=True).get()])
        self.assertEqual(row['whatsapp'], 'https://wa.me/2290162731957')
        html = self.client.get('/en/').content.decode()
        self.assertIn('class="reviews__eyebrow">What clients say', html)
        self.assertNotIn('Ce qu’ils en disent', html)
        # Un champ anglais déjà rempli n'est jamais écrasé.
        SiteConfig.objects.update(avis_surtitre_en='Testimonials')
        migration.fill_english_and_clean(apps, None)
        self.assertEqual(SiteConfig.objects.values_list('avis_surtitre_en', flat=True).get(), 'Testimonials')

    def test_hreflang_and_structured_data_in_both_languages(self):
        import json
        for lang in ('fr', 'en'):
            html = self.client.get(f'/{lang}/').content.decode()
            for code in ('fr', 'en', 'x-default'):
                self.assertIn(f'<link rel="alternate" hreflang="{code}" href=', html)
            data = json.loads(html.split('<script type="application/ld+json">')[1].split('</script>')[0])
            types = {node['@type'] for node in data['@graph']}
            self.assertTrue({'Person', 'ProfessionalService'} <= types, lang)
