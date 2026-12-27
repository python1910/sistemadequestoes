from django.contrib import admin
from .models import (
    Escola, Organizacao, Disciplina, NivelEscolaridade,
    Profissao, Exame, Questao, QuestaoTemporaria, VisitorSession
)


@admin.register(Escola)
class EscolaAdmin(admin.ModelAdmin):
    list_display = ['nome']
    search_fields = ['nome']


@admin.register(Organizacao)
class OrganizacaoAdmin(admin.ModelAdmin):
    list_display = ['nome']
    search_fields = ['nome']


@admin.register(Disciplina)
class DisciplinaAdmin(admin.ModelAdmin):
    list_display = ['nome']
    search_fields = ['nome']


@admin.register(NivelEscolaridade)
class NivelEscolaridadeAdmin(admin.ModelAdmin):
    list_display = ['nome']
    search_fields = ['nome']


@admin.register(Profissao)
class ProfissaoAdmin(admin.ModelAdmin):
    list_display = ['nome']
    search_fields = ['nome']


@admin.register(Exame)
class ExameAdmin(admin.ModelAdmin):
    list_display = ['titulo', 'escola', 'ano', 'processado', 'metodo_processamento']
    list_filter = ['processado', 'metodo_processamento', 'escola', 'ano']
    search_fields = ['titulo']


@admin.register(Questao)
class QuestaoAdmin(admin.ModelAdmin):
    list_display = ['numero_questao', 'exame', 'disciplina', 'ano', 'revisada']
    list_filter = ['revisada', 'disciplina', 'escola', 'ano']
    search_fields = ['pergunta_da_questao', 'url_slug']
    prepopulated_fields = {'url_slug': ('pergunta_da_questao',)}


@admin.register(QuestaoTemporaria)
class QuestaoTemporariaAdmin(admin.ModelAdmin):
    list_display = ['numero_questao', 'exame', 'metodo_processamento', 'processada']
    list_filter = ['processada', 'metodo_processamento']


@admin.register(VisitorSession)
class VisitorSessionAdmin(admin.ModelAdmin):
    list_display = ['session_key', 'questions_count_today', 'last_reset_date', 'created_at']
    list_filter = ['last_reset_date']
