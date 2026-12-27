from django.db import models
from django.utils.text import slugify
from django.urls import reverse


class Escola(models.Model):
    nome = models.CharField(max_length=100, unique=True)

    class Meta:
        verbose_name = 'Escola/Universidade'
        verbose_name_plural = 'Escolas/Universidades'
        ordering = ['nome']

    def __str__(self):
        return self.nome


class Organizacao(models.Model):
    nome = models.CharField(max_length=100, unique=True)

    class Meta:
        verbose_name = 'Organização'
        verbose_name_plural = 'Organizações'
        ordering = ['nome']

    def __str__(self):
        return self.nome


class Disciplina(models.Model):
    nome = models.CharField(max_length=100, unique=True)

    class Meta:
        verbose_name = 'Disciplina'
        verbose_name_plural = 'Disciplinas'
        ordering = ['nome']

    def __str__(self):
        return self.nome


class NivelEscolaridade(models.Model):
    nome = models.CharField(max_length=50, unique=True)

    class Meta:
        verbose_name = 'Nível de Escolaridade'
        verbose_name_plural = 'Níveis de Escolaridade'
        ordering = ['nome']

    def __str__(self):
        return self.nome


class Profissao(models.Model):
    nome = models.CharField(max_length=100, unique=True)

    class Meta:
        verbose_name = 'Profissão'
        verbose_name_plural = 'Profissões'
        ordering = ['nome']

    def __str__(self):
        return self.nome


class Exame(models.Model):
    titulo = models.CharField(max_length=200)
    arquivo_pdf = models.FileField(upload_to='pdfs/', blank=True, null=True)
    escola = models.ForeignKey(Escola, on_delete=models.CASCADE, related_name='exames')
    organizacao = models.ForeignKey(Organizacao, on_delete=models.CASCADE, related_name='exames')
    disciplina = models.ForeignKey(Disciplina, on_delete=models.CASCADE, related_name='exames')
    nivel_escolaridade = models.ForeignKey(NivelEscolaridade, on_delete=models.CASCADE, related_name='exames')
    profissao = models.ForeignKey(Profissao, on_delete=models.CASCADE, related_name='exames', blank=True, null=True)
    ano = models.IntegerField()
    processado = models.BooleanField(default=False)
    metodo_processamento = models.CharField(max_length=50, blank=True, null=True)
    data_criacao = models.DateTimeField(auto_now_add=True)
    data_atualizacao = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Exame'
        verbose_name_plural = 'Exames'
        ordering = ['-ano', 'titulo']

    def __str__(self):
        return f"{self.titulo} - {self.ano}"


class Questao(models.Model):
    ALTERNATIVA_CHOICES = [
        ('A', 'Alternativa A'),
        ('B', 'Alternativa B'),
        ('C', 'Alternativa C'),
        ('D', 'Alternativa D'),
        ('E', 'Alternativa E'),
    ]

    exame = models.ForeignKey(Exame, on_delete=models.CASCADE, related_name='questoes')
    numero_questao = models.PositiveIntegerField()
    pergunta_da_questao = models.CharField(max_length=5000)
    pergunta_da_questao_com_imagem = models.ImageField(upload_to='question_images/', blank=True, null=True)
    resposta_alternativa1 = models.CharField(max_length=400, verbose_name='Alternativa A')
    resposta_alternativa2 = models.CharField(max_length=400, verbose_name='Alternativa B')
    resposta_alternativa3 = models.CharField(max_length=400, verbose_name='Alternativa C')
    resposta_alternativa4 = models.CharField(max_length=400, verbose_name='Alternativa D')
    resposta_alternativa5 = models.CharField(max_length=400, blank=True, null=True, verbose_name='Alternativa E')
    resposta_correta = models.CharField(max_length=1, choices=ALTERNATIVA_CHOICES)
    url_slug = models.SlugField(max_length=250, unique=True, blank=True)
    escola = models.ForeignKey(Escola, on_delete=models.CASCADE, related_name='questoes')
    organizacao = models.ForeignKey(Organizacao, on_delete=models.CASCADE, related_name='questoes')
    disciplina = models.ForeignKey(Disciplina, on_delete=models.CASCADE, related_name='questoes')
    nivel_escolaridade = models.ForeignKey(NivelEscolaridade, on_delete=models.CASCADE, related_name='questoes')
    profissao = models.ForeignKey(Profissao, on_delete=models.CASCADE, related_name='questoes', blank=True, null=True)
    ano = models.IntegerField()
    chroma_id = models.CharField(max_length=100, blank=True, null=True)
    revisada = models.BooleanField(default=False)
    data_criacao = models.DateTimeField(auto_now_add=True)
    data_atualizacao = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Questão'
        verbose_name_plural = 'Questões'
        ordering = ['exame', 'numero_questao']
        unique_together = ['exame', 'numero_questao']

    def save(self, *args, **kwargs):
        if not self.url_slug:
            base_slug = slugify(f"{self.exame.titulo}-questao-{self.numero_questao}")
            slug = base_slug
            counter = 1
            while Questao.objects.filter(url_slug=slug).exclude(pk=self.pk).exists():
                slug = f"{base_slug}-{counter}"
                counter += 1
            self.url_slug = slug
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse('question_detail', kwargs={'slug': self.url_slug})

    def __str__(self):
        return f"Questão {self.numero_questao} - {self.exame.titulo}"


class QuestaoTemporaria(models.Model):
    exame = models.ForeignKey(Exame, on_delete=models.CASCADE, related_name='questoes_temporarias')
    numero_questao = models.PositiveIntegerField()
    pergunta_extraida = models.TextField()
    alternativas_extraidas = models.JSONField(default=dict)
    imagem_base64 = models.TextField(blank=True, null=True)
    metodo_processamento = models.CharField(max_length=50)
    processada = models.BooleanField(default=False)
    data_criacao = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Questão Temporária'
        verbose_name_plural = 'Questões Temporárias'
        ordering = ['exame', 'numero_questao']

    def __str__(self):
        return f"Temp: Questão {self.numero_questao} - {self.exame.titulo}"


class VisitorSession(models.Model):
    session_key = models.CharField(max_length=100, unique=True)
    questions_answered = models.JSONField(default=list)
    questions_count_today = models.PositiveIntegerField(default=0)
    last_reset_date = models.DateField(auto_now_add=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Sessão de Visitante'
        verbose_name_plural = 'Sessões de Visitantes'

    def __str__(self):
        return f"Sessão: {self.session_key}"
