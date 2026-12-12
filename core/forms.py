from django import forms
from django.utils.translation import gettext_lazy as _, pgettext_lazy

from .models import BudgetRange, ContactMessage


class ContactForm(forms.ModelForm):
    """Formulaire de contact du site public. Les fourchettes de budget viennent de l'admin."""

    budget = forms.ChoiceField(label=_('Budget estimé'), required=False)
    # Champ piège : invisible pour les humains, rempli par les robots.
    website = forms.CharField(required=False, widget=forms.TextInput(attrs={
        'tabindex': '-1', 'autocomplete': 'off',
    }))

    class Meta:
        model = ContactMessage
        fields = ('nom', 'email', 'budget', 'message')
        labels = {
            'nom': _('Nom'),
            'email': pgettext_lazy('formulaire de contact', 'Email'),
            'message': _('Votre projet'),
        }
        widgets = {
            'nom': forms.TextInput(attrs={'autocomplete': 'name', 'maxlength': 100}),
            'email': forms.EmailInput(attrs={'autocomplete': 'email'}),
            'message': forms.Textarea(attrs={'rows': 4, 'minlength': 10}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        ranges = list(BudgetRange.objects.filter(visible=True).values_list('libelle', flat=True))
        if ranges:
            self.fields['budget'].choices = [('', _('Choisir une fourchette'))] + [(r, r) for r in ranges]
        else:
            del self.fields['budget']
        for name, field in self.fields.items():
            if name != 'website':
                field.widget.attrs['aria-describedby'] = f'id_{name}-error'

    def clean_nom(self):
        return self.cleaned_data['nom'].strip()

    def clean_message(self):
        message = self.cleaned_data['message'].strip()
        if len(message) < 10:
            raise forms.ValidationError(_('Décrivez votre projet en quelques mots (10 caractères minimum).'))
        return message

    @property
    def is_spam(self):
        return bool(self.cleaned_data.get('website'))
