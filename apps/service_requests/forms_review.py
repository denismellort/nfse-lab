"""Formulário de devolução usado pela jornada de revisão do contador."""
from django import forms


class ReturnForFixForm(forms.Form):
    """Motivo obrigatório da devolução.

    ``status``, ``company`` e o ator nunca são campos deste formulário: são
    definidos exclusivamente pela view (autenticação) e pelos serviços de
    domínio (``services.return_for_fix``).
    """

    motivo = forms.CharField(
        label="Motivo da devolução",
        max_length=2000,
        widget=forms.Textarea(attrs={"rows": 4}),
    )

    def clean_motivo(self):
        motivo = self.cleaned_data["motivo"].strip()
        if not motivo:
            raise forms.ValidationError(
                "Informe um motivo para devolver a solicitação para correção."
            )
        return motivo
