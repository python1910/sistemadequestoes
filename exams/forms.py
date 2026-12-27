from django import forms
from .models import (
    Exame, Questao, QuestaoTemporaria, Escola, Organizacao,
    Disciplina, NivelEscolaridade, Profissao
)


class ExameUploadForm(forms.ModelForm):
    class Meta:
        model = Exame
        fields = ['titulo', 'arquivo_pdf', 'escola', 'organizacao',
                  'disciplina', 'nivel_escolaridade', 'profissao', 'ano']
        widgets = {
            'titulo': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Título do Exame'}),
            'arquivo_pdf': forms.FileInput(attrs={'class': 'form-control', 'accept': '.pdf'}),
            'escola': forms.Select(attrs={'class': 'form-control'}),
            'organizacao': forms.Select(attrs={'class': 'form-control'}),
            'disciplina': forms.Select(attrs={'class': 'form-control'}),
            'nivel_escolaridade': forms.Select(attrs={'class': 'form-control'}),
            'profissao': forms.Select(attrs={'class': 'form-control'}),
            'ano': forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Ano'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Tornar arquivo_pdf opcional no formulário
        self.fields['arquivo_pdf'].required = False


class QuestaoReviewForm(forms.Form):
    pergunta_da_questao = forms.CharField(
        max_length=5000,
        widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 4}),
        label='Pergunta da Questão'
    )
    resposta_alternativa1 = forms.CharField(
        max_length=400,
        widget=forms.TextInput(attrs={'class': 'form-control'}),
        label='Alternativa A'
    )
    resposta_alternativa2 = forms.CharField(
        max_length=400,
        widget=forms.TextInput(attrs={'class': 'form-control'}),
        label='Alternativa B'
    )
    resposta_alternativa3 = forms.CharField(
        max_length=400,
        widget=forms.TextInput(attrs={'class': 'form-control'}),
        label='Alternativa C'
    )
    resposta_alternativa4 = forms.CharField(
        max_length=400,
        widget=forms.TextInput(attrs={'class': 'form-control'}),
        label='Alternativa D'
    )
    resposta_alternativa5 = forms.CharField(
        max_length=400,
        widget=forms.TextInput(attrs={'class': 'form-control'}),
        label='Alternativa E',
        required=False
    )
    resposta_correta = forms.ChoiceField(
        choices=Questao.ALTERNATIVA_CHOICES,
        widget=forms.RadioSelect(attrs={'class': 'form-check-input'}),
        label='Resposta Correta'
    )
    url_slug = forms.SlugField(
        max_length=250,
        widget=forms.TextInput(attrs={'class': 'form-control'}),
        label='URL Slug',
        required=False
    )
    escola = forms.ModelChoiceField(
        queryset=Escola.objects.all(),
        widget=forms.Select(attrs={'class': 'form-control'}),
        label='Escola/Universidade'
    )
    organizacao = forms.ModelChoiceField(
        queryset=Organizacao.objects.all(),
        widget=forms.Select(attrs={'class': 'form-control'}),
        label='Organização'
    )
    disciplina = forms.ModelChoiceField(
        queryset=Disciplina.objects.all(),
        widget=forms.Select(attrs={'class': 'form-control'}),
        label='Disciplina'
    )
    nivel_escolaridade = forms.ModelChoiceField(
        queryset=NivelEscolaridade.objects.all(),
        widget=forms.Select(attrs={'class': 'form-control'}),
        label='Nível de Escolaridade'
    )
    profissao = forms.ModelChoiceField(
        queryset=Profissao.objects.all(),
        widget=forms.Select(attrs={'class': 'form-control'}),
        label='Profissão',
        required=False
    )
    ano = forms.IntegerField(
        widget=forms.NumberInput(attrs={'class': 'form-control'}),
        label='Ano'
    )


class SearchForm(forms.Form):
    escola = forms.ModelChoiceField(
        queryset=Escola.objects.all(),
        widget=forms.Select(attrs={'class': 'form-control'}),
        label='Escola/Universidade',
        required=False,
        empty_label='Todas as Escolas'
    )
    organizacao = forms.ModelChoiceField(
        queryset=Organizacao.objects.all(),
        widget=forms.Select(attrs={'class': 'form-control'}),
        label='Organização',
        required=False,
        empty_label='Todas as Organizações'
    )
    disciplina = forms.ModelChoiceField(
        queryset=Disciplina.objects.all(),
        widget=forms.Select(attrs={'class': 'form-control'}),
        label='Disciplina',
        required=False,
        empty_label='Todas as Disciplinas'
    )
    nivel_escolaridade = forms.ModelChoiceField(
        queryset=NivelEscolaridade.objects.all(),
        widget=forms.Select(attrs={'class': 'form-control'}),
        label='Nível de Escolaridade',
        required=False,
        empty_label='Todos os Níveis'
    )
    profissao = forms.ModelChoiceField(
        queryset=Profissao.objects.all(),
        widget=forms.Select(attrs={'class': 'form-control'}),
        label='Profissão',
        required=False,
        empty_label='Todas as Profissões'
    )
    ano = forms.IntegerField(
        widget=forms.NumberInput(attrs={'class': 'form-control', 'placeholder': 'Ano'}),
        label='Ano',
        required=False
    )
    texto_busca = forms.CharField(
        max_length=500,
        widget=forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Buscar por texto...'}),
        label='Busca por Texto',
        required=False
    )
