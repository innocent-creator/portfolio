"""Normalisation des liens saisis dans l'admin et des textes alternatifs.

Quelle que soit la saisie (« linkedin.com/in/x », « http://… », « +229 01 23 45 67 89 »,
« https://wa.me//+229… », « api.whatsapp.com/send?phone=… »), le site affiche un lien propre.
"""
import re

_HTTP_PREFIX = re.compile(r'^\s*(?:https?:)?/{2,}', re.I)
_OTHER_SCHEME = re.compile(r'^[a-z][a-z0-9+.-]*:(?!\d)', re.I)  # mailto:, javascript:… (pas « hote:8000 »)
_WA_PHONE_PARAM = re.compile(r'[?&]phone=([^&#]*)', re.I)
_WA_ME = re.compile(r'wa\.me/+([^?#]*)', re.I)


def https_url(value):
    """« exemple.com/x », « http://exemple.com/x », « //exemple.com » → « https://exemple.com/x ».
    Un autre schéma (mailto:, javascript:…) est laissé tel quel : la validation le refusera."""
    value = (value or '').strip()
    if not value:
        return ''
    if _HTTP_PREFIX.match(value):
        return 'https://' + _HTTP_PREFIX.sub('', value)
    if _OTHER_SCHEME.match(value):
        return value
    return 'https://' + value


def whatsapp_url(value):
    """Lien WhatsApp canonique : https://wa.me/ suivi des chiffres du numéro (indicatif compris).
    Accepte un numéro (« +229 01 23 45 67 89 », « 00229… ») ou un lien wa.me / api.whatsapp.com.
    Sans aucun chiffre, la saisie est rendue telle quelle : la validation la refusera."""
    value = (value or '').strip()
    if not value:
        return ''
    match = _WA_PHONE_PARAM.search(value) or _WA_ME.search(value)
    digits = re.sub(r'\D', '', match.group(1) if match else value)
    if digits.startswith('00'):
        digits = digits[2:]
    return f'https://wa.me/{digits}' if digits else value


def clean_alt(text):
    """Texte alternatif sans point final (« Delivery App. » → « Delivery App »).
    Les points de suspension (« … », « ... ») sont gardés."""
    text = (text or '').strip()
    if text.endswith('.') and not text.endswith('..'):
        text = text[:-1].rstrip()
    return text
