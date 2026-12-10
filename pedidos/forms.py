from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserCreationForm

from .models import Cargo, ErroProcesso, Perfil

User = get_user_model()


class CriarUsuarioForm(UserCreationForm):
    cargo = forms.ChoiceField(choices=Cargo.choices, label="Cargo/função")

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ("username", "first_name")

    def save(self, commit=True):
        usuario = super().save(commit=commit)
        if commit:
            Perfil.objects.create(usuario=usuario, cargo=self.cleaned_data["cargo"])
        return usuario


class AlterarCargoForm(forms.Form):
    cargo = forms.ChoiceField(choices=Cargo.choices, label="Novo cargo")


class ErroProcessoForm(forms.ModelForm):
    class Meta:
        model = ErroProcesso
        fields = ("tipo", "descricao")
        widgets = {"descricao": forms.Textarea(attrs={"rows": 2})}
