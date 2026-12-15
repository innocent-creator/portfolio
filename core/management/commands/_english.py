"""Traductions anglaises proposées par « manage.py fill_english », clé = texte français exact.

Les marqueurs *mot* (italique), emojis et flèches sont conservés. Un texte français modifié
dans l'admin n'a plus de proposition : la commande le signale au lieu de deviner.
"""

ENGLISH = {
    # ── Configuration du site : en-tête et hero ──
    'Développeur Web Fullstack': 'Full-Stack Web Developer',
    'Développeur fullstack': 'Full-stack developer',
    'Démarrer un projet': 'Start a project',
    'Disponible pour de nouveaux projets': 'Available for new projects',
    'Je transforme vos idées en *produits web* qui font tourner votre business.':
        'I turn your ideas into *web products* that keep your business running.',
    'Je conçois des applications web performantes, élégantes et sur mesure depuis le Bénin 🇧🇯':
        'I design fast, elegant, custom web applications from Benin 🇧🇯',
    "Développeur fullstack basé au Bénin. J'accompagne startups et PME, partout dans le monde, de l'idée au déploiement avec Django, FastAPI et React.":
        'Full-stack developer based in Benin. I help startups and SMEs around the world go from idea to launch with Django, FastAPI and React.',
    'Voir mes projets →': 'See my work →',
    'Réserver un appel': 'Book a call',
    'Réserver un appel →': 'Book a call →',
    'Stack principale': 'Core stack',
    "ans d'expérience": 'years of experience',
    'projets réalisés': 'projects delivered',
    'clients satisfaits': 'happy clients',

    # ── À propos ──
    'À propos': 'About',
    'Du code, oui.': 'Code, yes.',
    'Mais surtout des *résultats*.': 'But above all, *results*.',
    "Développeur web fullstack passionné avec plus de 3 ans d'expérience dans la création d'applications web modernes. Je transforme des idées complexes en solutions digitales simples et efficaces, avec une forte expertise sur Django, FastAPI et React.":
        'Full-stack web developer with 3+ years of experience building modern web applications. I turn complex ideas into simple, effective digital solutions, with deep expertise in Django, FastAPI and React.',
    "Je ne livre pas seulement des fonctionnalités : je cherche d'abord à comprendre votre problème métier, puis je construis l'outil le plus simple qui le résout vraiment.\n\nPlateformes e-commerce, API, tableaux de bord, outils internes : je conçois des solutions solides, rapides et faciles à faire évoluer, avec une expertise forte sur Django, FastAPI et React.":
        "I don't just ship features: I start by understanding your business problem, then build the simplest tool that truly solves it.\n\nE-commerce platforms, APIs, dashboards, internal tools: I build solid, fast solutions that are easy to grow, with deep expertise in Django, FastAPI and React.",
    'ans à livrer des projets web en production': 'years shipping web projects to production',
    'Prêt pour votre prochain projet.': 'Ready for your next project.',
    'Actuellement complet': 'Currently fully booked',
    'Me laisser un message': 'Leave me a message',
    'Basé au Bénin, je travaille avec le monde': 'Based in Benin, working worldwide',
    'Cotonou, Bénin 🇧🇯': 'Cotonou, Benin 🇧🇯',
    'Cotonou, Bénin': 'Cotonou, Benin',
    'Français, Anglais': 'French, English',
    'Français · Anglais': 'French · English',

    # ── Services ──
    'Services': 'Services',
    'Ce que je fais *pour vous*': 'What I do *for you*',
    'Six façons concrètes de faire avancer votre activité.': 'Six practical ways to move your business forward.',
    'En discuter →': "Let's talk →",
    'Développement Web sur mesure': 'Custom Web Development',
    'Développement web sur mesure': 'Custom web development',
    "Création d'applications web complètes et performantes, de la conception à la mise en production. Front-end soigné, back-end robuste.":
        'Complete, high-performance web applications, from design to production. Polished front end, robust back end.',
    'Sites et applications pensés pour vos utilisateurs et vos objectifs.': 'Websites and apps built around your users and your goals.',
    'API REST & Microservices': 'REST APIs & Microservices',
    'API REST & microservices': 'REST APIs & microservices',
    "Conception et développement d'APIs RESTful scalables avec documentation Swagger, authentification JWT et tests automatisés.":
        'Design and development of scalable RESTful APIs with Swagger documentation, JWT authentication and automated tests.',
    'Des back-ends rapides et sécurisés qui connectent vos outils.': 'Fast, secure back ends that connect your tools.',
    'Dashboards & Analytics': 'Dashboards & Analytics',
    'Dashboards & analytics': 'Dashboards & analytics',
    'Tableaux de bord interactifs pour visualiser vos données métier en temps réel avec graphiques, exports et alertes automatiques.':
        'Interactive dashboards to see your business data in real time, with charts, exports and automatic alerts.',
    'Vos données transformées en décisions claires.': 'Your data, turned into clear decisions.',
    'Applications Métier': 'Business Applications',
    'Applications métier': 'Business applications',
    'Développement de logiciels de gestion personnalisés : CRM, ERP, facturation, RH, stock — adaptés à vos processus spécifiques.':
        'Custom management software (CRM, ERP, invoicing, HR, inventory) tailored to the way you work.',
    'CRM, ERP, RH, gestion de stock adaptés à votre façon de travailler.': 'CRM, ERP, HR and inventory tools that fit the way you work.',
    'Consulting & Architecture': 'Consulting & Architecture',
    'Conseil & architecture': 'Consulting & architecture',
    'Audit de code, refactoring, choix technologiques, mise en place de CI/CD et bonnes pratiques de développement pour votre équipe.':
        'Code audits, refactoring, technology choices, CI/CD setup and development best practices for your team.',
    "Les bons choix techniques avant d'écrire la première ligne.": 'The right technical choices before the first line of code.',
    'Maintenance & Optimisation': 'Maintenance & Optimization',
    'Maintenance & optimisation': 'Maintenance & optimization',
    'Suivi et maintenance de vos applications existantes, optimisation des performances, correction de bugs et mises à jour de sécurité.':
        'Ongoing support for your existing applications: performance tuning, bug fixes and security updates.',
    'Un produit qui reste rapide, à jour et fiable dans le temps.': 'A product that stays fast, up to date and reliable over time.',

    # ── Projets ──
    'Projets sélectionnés': 'Selected work',
    'Des problèmes réels, *des solutions qui tournent.*': 'Real problems, *solutions that work.*',
    'Plateforme E-commerce B2B': 'B2B E-commerce Platform',
    'Plateforme e-commerce B2B': 'B2B e-commerce platform',
    'Application e-commerce complète avec gestion des commandes, paiements en ligne, tableau de bord vendeur et système de facturation automatique.':
        'Full e-commerce application with order management, online payments, a seller dashboard and automatic invoicing.',
    'Catalogue, commandes en gros et paiement en ligne pour des clients professionnels.':
        'Catalog, bulk ordering and online payment for business customers.',
    'Les commandes des revendeurs arrivaient par WhatsApp et tableur : erreurs de stock, relances manuelles et 3 jours en moyenne pour confirmer une commande.':
        'Reseller orders came in through WhatsApp and spreadsheets: stock errors, manual follow-ups and an average of 3 days to confirm an order.',
    'Un catalogue B2B avec prix par client, panier en gros, paiement Stripe et synchronisation du stock en temps réel. Back-end Django + DRF, interface React.':
        'A B2B catalog with per-customer pricing, bulk cart, Stripe payments and real-time stock sync. Django + DRF back end, React front end.',
    'Commandes confirmées en quelques minutes, zéro rupture non signalée depuis le lancement et 40 % de temps administratif en moins.':
        'Orders confirmed in minutes, zero unreported stock-outs since launch and 40% less admin time.',
    'API de Gestion RH': 'HR Management API',
    'API de gestion RH': 'HR management API',
    'API REST robuste pour la gestion des ressources humaines : employés, congés, paie, évaluations de performance et rapports automatisés.':
        'Robust REST API for human resources: employees, leave, payroll, performance reviews and automated reports.',
    'Gestion des employés, des congés et des rôles, sécurisée par JWT.': 'Employee, leave and role management, secured with JWT.',
    'Dashboard Analytics': 'Analytics Dashboard',
    'Dashboard analytics': 'Analytics dashboard',
    "Tableau de bord interactif pour l'analyse de données commerciales avec graphiques temps réel, exports PDF/Excel et alertes automatisées.":
        'Interactive dashboard for sales data analysis, with real-time charts, PDF/Excel exports and automated alerts.',
    'Application de Livraison': 'Delivery App',
    'Application de livraison': 'Delivery app',
    'Système de gestion de livraisons avec suivi en temps réel, gestion des livreurs, notifications push et interface client mobile-first.':
        'Delivery management system with real-time tracking, courier management, push notifications and a mobile-first customer interface.',
    'Portail Éducatif LMS': 'LMS Learning Portal',
    'Portail éducatif LMS': 'LMS learning portal',
    "Plateforme d'apprentissage en ligne avec cours vidéo, quiz interactifs, certificats, suivi de progression et espace enseignant complet.":
        'Online learning platform with video courses, interactive quizzes, certificates, progress tracking and a full teacher area.',
    'Système de Réservation': 'Booking System',
    'Système de réservation': 'Booking system',
    'Application de réservation en ligne pour hôtels et gîtes avec calendrier de disponibilités, paiement sécurisé et confirmation par email.':
        'Online booking app for hotels and guesthouses, with an availability calendar, secure payment and email confirmation.',

    # ── Méthode ──
    'Comment on travaille ensemble': 'How we work together',
    'Comprendre': 'Discover',
    'Un appel pour cerner votre besoin, vos utilisateurs et vos priorités.': 'A call to understand your needs, your users and your priorities.',
    'Concevoir': 'Design',
    'Une proposition claire : périmètre, architecture, délais et budget.': 'A clear proposal: scope, architecture, timeline and budget.',
    'Développer': 'Build',
    'Des livraisons régulières que vous testez au fur et à mesure.': 'Regular releases you can test as we go.',
    'Livrer & suivre': 'Launch & support',
    'Mise en ligne, documentation et accompagnement après le lancement.': 'Go-live, documentation and support after launch.',

    # ── Avis ──
    'Ce qu’ils en disent': 'What clients say',
    'Ce qu’en disent mes *clients*': 'What my *clients* say',
    'CEO, TechBenin Solutions': 'CEO, TechBenin Solutions',
    'Directrice Digitale, AfricaTech': 'Head of Digital, AfricaTech',
    'Directrice digitale': 'Head of Digital',
    'CTO, StartupGhana': 'CTO, StartupGhana',
    'CEO': 'CEO',
    'CTO': 'CTO',
    'Innocent a développé notre plateforme e-commerce en un temps record avec une qualité de code irréprochable. Son expertise Django et sa réactivité font de lui un freelance de confiance. Je le recommande vivement pour tout projet web.':
        'Innocent built our e-commerce platform in record time, with flawless code quality. His Django expertise and responsiveness make him a freelancer you can trust. I highly recommend him for any web project.',
    'Excellent travail sur notre API de gestion RH ! Innocent comprend rapidement les besoins métier et livre des solutions propres et bien documentées. La communication a été parfaite tout au long du projet.':
        'Excellent work on our HR management API! Innocent quickly grasps business needs and delivers clean, well-documented solutions. Communication was perfect throughout the project.',
    'Un développeur sérieux, ponctuel et passionné par son travail. Notre dashboard analytics a dépassé toutes nos attentes tant au niveau des performances que du design. Nous collaborons toujours ensemble.':
        'A reliable, punctual developer who is passionate about his work. Our analytics dashboard exceeded all our expectations, in both performance and design. We still work together today.',
    '[Citation de démonstration — remplacez-la par le vrai témoignage dans l’admin.]':
        '[Demo quote — replace it with the real testimonial in the admin.]',
    '[Citation de démonstration.]': '[Demo quote.]',

    # ── Contact, pied de page ──
    'Un projet en tête ? *Parlons-en.*': "Have a project in mind? *Let's talk.*",
    'Réponse sous 24 h. Premier appel gratuit, sans engagement.': 'Reply within 24 hours. First call is free, no commitment.',
    'Des applications web solides pour startups et PME, conçues depuis le Bénin.': 'Solid web applications for startups and SMEs, built from Benin.',
    'Innocent ATCHA — Développeur fullstack, Bénin': 'Innocent ATCHA — Full-stack developer, Benin',
    'Moins de 1 000 €': 'Under €1,000',
    '1 000 – 3 000 €': '€1,000 – €3,000',
    '3 000 – 8 000 €': '€3,000 – €8,000',
    'Plus de 8 000 €': 'Over €8,000',

    # ── SEO ──
    'Innocent ATCHA — Développeur Django, FastAPI & React | Bénin': 'Innocent ATCHA — Django, FastAPI & React Developer | Benin',
    'Développeur fullstack Django, FastAPI et React basé au Bénin. Applications web, API et dashboards pour startups et PME du monde entier.':
        'Full-stack Django, FastAPI and React developer based in Benin. Web apps, APIs and dashboards for startups and SMEs worldwide.',
    'Développeur fullstack basé au Bénin : applications web, API et dashboards pour startups et PME du monde entier.':
        'Full-stack developer based in Benin: web apps, APIs and dashboards for startups and SMEs worldwide.',
}
