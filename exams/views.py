import os
import base64
import json
from datetime import date
from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib import messages
from django.core.files.base import ContentFile
from django.conf import settings
from django.views.decorators.http import require_POST
from django.core.paginator import Paginator
from django.db import IntegrityError

from .models import (
    Exame, Questao, QuestaoTemporaria, VisitorSession,
    Escola, Organizacao, Disciplina, NivelEscolaridade, Profissao
)
from .forms import ExameUploadForm, QuestaoReviewForm, SearchForm
from .processors import (
    ChromaManager, DoclingProcessor,
    PyMuPDFProcessor, DoclingPyMuPDFProcessor
)


def home(request):
    total_questoes = Questao.objects.filter(revisada=True).count()
    total_exames = Exame.objects.filter(processado=True).count()

    questoes_recentes = Questao.objects.filter(revisada=True).order_by('-data_criacao')[:10]

    context = {
        'total_questoes': total_questoes,
        'total_exames': total_exames,
        'questoes_recentes': questoes_recentes,
    }
    return render(request, 'exams/home.html', context)


def search_questions(request):
    form = SearchForm(request.GET or None)
    questoes = Questao.objects.filter(revisada=True)

    if form.is_valid():
        if form.cleaned_data.get('escola'):
            questoes = questoes.filter(escola=form.cleaned_data['escola'])
        if form.cleaned_data.get('organizacao'):
            questoes = questoes.filter(organizacao=form.cleaned_data['organizacao'])
        if form.cleaned_data.get('disciplina'):
            questoes = questoes.filter(disciplina=form.cleaned_data['disciplina'])
        if form.cleaned_data.get('nivel_escolaridade'):
            questoes = questoes.filter(nivel_escolaridade=form.cleaned_data['nivel_escolaridade'])
        if form.cleaned_data.get('profissao'):
            questoes = questoes.filter(profissao=form.cleaned_data['profissao'])
        if form.cleaned_data.get('ano'):
            questoes = questoes.filter(ano=form.cleaned_data['ano'])

        if form.cleaned_data.get('texto_busca'):
            try:
                chroma = ChromaManager()

                filters = {}
                if form.cleaned_data.get('escola'):
                    filters['escola'] = form.cleaned_data['escola'].nome
                if form.cleaned_data.get('disciplina'):
                    filters['disciplina'] = form.cleaned_data['disciplina'].nome

                results = chroma.search_questions(
                    form.cleaned_data['texto_busca'],
                    n_results=50,
                    filters=filters if filters else None
                )

                if results and results['ids'] and results['ids'][0]:
                    chroma_ids = results['ids'][0]
                    questoes = questoes.filter(chroma_id__in=chroma_ids)
            except Exception as e:
                print(f"Erro na busca ChromaDB: {e}")

    paginator = Paginator(questoes, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)

    context = {
        'form': form,
        'page_obj': page_obj,
    }
    return render(request, 'exams/search.html', context)


def question_detail(request, slug):
    questao = get_object_or_404(Questao, url_slug=slug, revisada=True)

    session_key = request.session.session_key
    if not session_key:
        request.session.create()
        session_key = request.session.session_key

    visitor, created = VisitorSession.objects.get_or_create(session_key=session_key)

    if visitor.last_reset_date != date.today():
        visitor.questions_count_today = 0
        visitor.last_reset_date = date.today()
        visitor.save()

    if visitor.questions_count_today >= settings.MAX_QUESTIONS_PER_DAY:
        return render(request, 'exams/limit_reached.html')

    if questao.id not in visitor.questions_answered:
        visitor.questions_answered.append(questao.id)
        visitor.questions_count_today += 1
        visitor.save()

    context = {
        'questao': questao,
        'remaining_questions': settings.MAX_QUESTIONS_PER_DAY - visitor.questions_count_today,
    }
    return render(request, 'exams/question_detail.html', context)


@require_POST
def check_answer(request, questao_id):
    questao = get_object_or_404(Questao, id=questao_id)

    data = json.loads(request.body)
    selected_answer = data.get('answer', '')

    is_correct = selected_answer == questao.resposta_correta

    return JsonResponse({
        'correct': is_correct,
        'correct_answer': questao.resposta_correta
    })


@staff_member_required
def admin_upload_docling(request):
    if request.method == 'POST':
        form = ExameUploadForm(request.POST, request.FILES)
        if form.is_valid():
            exame = form.save(commit=False)
            exame.metodo_processamento = 'docling'
            exame.save()

            try:
                processor = DoclingProcessor()
                pdf_path = exame.arquivo_pdf.path
                count = processor.process_and_store(pdf_path, exame)

                if count > 0:
                    messages.success(request, f'PDF processado com sucesso! {count} questões extraídas com DOCLING.')
                    return redirect('admin_review_questions', exame_id=exame.id)
                else:
                    messages.warning(request, 'Nenhuma questão foi extraída do PDF. Verifique o formato do arquivo.')
                    return redirect('admin_dashboard')
            except Exception as e:
                messages.error(request, f'Erro ao processar PDF: {str(e)}')
                exame.delete()
    else:
        form = ExameUploadForm()

    return render(request, 'exams/admin/upload_docling.html', {'form': form})


@staff_member_required
def admin_upload_pymupdf(request):
    if request.method == 'POST':
        form = ExameUploadForm(request.POST, request.FILES)
        if form.is_valid():
            exame = form.save(commit=False)
            exame.metodo_processamento = 'pymupdf'
            exame.save()

            try:
                processor = PyMuPDFProcessor()
                pdf_path = exame.arquivo_pdf.path
                count = processor.process_and_store(pdf_path, exame)

                if count > 0:
                    messages.success(request, f'PDF processado com sucesso! {count} questões extraídas com PyMuPDF.')
                    return redirect('admin_review_questions', exame_id=exame.id)
                else:
                    messages.warning(request, 'Nenhuma questão foi extraída do PDF. Verifique o formato do arquivo.')
                    return redirect('admin_dashboard')
            except Exception as e:
                messages.error(request, f'Erro ao processar PDF: {str(e)}')
                exame.delete()
    else:
        form = ExameUploadForm()

    return render(request, 'exams/admin/upload_pymupdf.html', {'form': form})


@staff_member_required
def admin_upload_docling_pymupdf(request):
    if request.method == 'POST':
        form = ExameUploadForm(request.POST, request.FILES)
        if form.is_valid():
            exame = form.save(commit=False)
            exame.metodo_processamento = 'docling_pymupdf'
            exame.save()

            try:
                processor = DoclingPyMuPDFProcessor()
                pdf_path = exame.arquivo_pdf.path
                count = processor.process_and_store(pdf_path, exame)

                if count > 0:
                    messages.success(request, f'PDF processado com sucesso! {count} questões extraídas com DOCLING+PyMuPDF.')
                    return redirect('admin_review_questions', exame_id=exame.id)
                else:
                    messages.warning(request, 'Nenhuma questão foi extraída do PDF. Verifique o formato do arquivo.')
                    return redirect('admin_dashboard')
            except Exception as e:
                messages.error(request, f'Erro ao processar PDF: {str(e)}')
                exame.delete()
    else:
        form = ExameUploadForm()

    return render(request, 'exams/admin/upload_docling_pymupdf.html', {'form': form})


@staff_member_required
def admin_review_questions(request, exame_id):
    exame = get_object_or_404(Exame, id=exame_id)
    questoes_temp = QuestaoTemporaria.objects.filter(exame=exame, processada=False).order_by('numero_questao')

    if not questoes_temp.exists():
        exame.processado = True
        exame.save()
        messages.success(request, 'Todas as questões foram revisadas!')
        return redirect('admin_dashboard')

    questao_temp = questoes_temp.first()

    # Verificar se já existe uma questão com este número para este exame
    questao_existente = Questao.objects.filter(
        exame=exame,
        numero_questao=questao_temp.numero_questao
    ).first()

    if questao_existente:
        # Se já existe, marcar a temporária como processada e pular
        questao_temp.processada = True
        questao_temp.save()
        messages.info(request, f'Questão {questao_temp.numero_questao} já existe. Pulando para a próxima.')
        return redirect('admin_review_questions', exame_id=exame.id)

    if request.method == 'POST':
        form = QuestaoReviewForm(request.POST)
        if form.is_valid():
            try:
                image_file = None
                if questao_temp.imagem_base64:
                    try:
                        image_data = base64.b64decode(questao_temp.imagem_base64)
                        image_file = ContentFile(image_data, name=f'questao_{questao_temp.id}.png')
                    except Exception as e:
                        print(f"Erro ao decodificar imagem: {e}")

                # Usar get_or_create para evitar duplicatas
                questao, created = Questao.objects.get_or_create(
                    exame=exame,
                    numero_questao=questao_temp.numero_questao,
                    defaults={
                        'pergunta_da_questao': form.cleaned_data['pergunta_da_questao'],
                        'pergunta_da_questao_com_imagem': image_file,
                        'resposta_alternativa1': form.cleaned_data['resposta_alternativa1'],
                        'resposta_alternativa2': form.cleaned_data['resposta_alternativa2'],
                        'resposta_alternativa3': form.cleaned_data['resposta_alternativa3'],
                        'resposta_alternativa4': form.cleaned_data['resposta_alternativa4'],
                        'resposta_alternativa5': form.cleaned_data.get('resposta_alternativa5', ''),
                        'resposta_correta': form.cleaned_data['resposta_correta'],
                        'url_slug': form.cleaned_data.get('url_slug', ''),
                        'escola': form.cleaned_data['escola'],
                        'organizacao': form.cleaned_data['organizacao'],
                        'disciplina': form.cleaned_data['disciplina'],
                        'nivel_escolaridade': form.cleaned_data['nivel_escolaridade'],
                        'profissao': form.cleaned_data.get('profissao'),
                        'ano': form.cleaned_data['ano'],
                        'revisada': True
                    }
                )

                if not created:
                    # Atualizar questão existente
                    questao.pergunta_da_questao = form.cleaned_data['pergunta_da_questao']
                    if image_file:
                        questao.pergunta_da_questao_com_imagem = image_file
                    questao.resposta_alternativa1 = form.cleaned_data['resposta_alternativa1']
                    questao.resposta_alternativa2 = form.cleaned_data['resposta_alternativa2']
                    questao.resposta_alternativa3 = form.cleaned_data['resposta_alternativa3']
                    questao.resposta_alternativa4 = form.cleaned_data['resposta_alternativa4']
                    questao.resposta_alternativa5 = form.cleaned_data.get('resposta_alternativa5', '')
                    questao.resposta_correta = form.cleaned_data['resposta_correta']
                    if form.cleaned_data.get('url_slug'):
                        questao.url_slug = form.cleaned_data['url_slug']
                    questao.escola = form.cleaned_data['escola']
                    questao.organizacao = form.cleaned_data['organizacao']
                    questao.disciplina = form.cleaned_data['disciplina']
                    questao.nivel_escolaridade = form.cleaned_data['nivel_escolaridade']
                    questao.profissao = form.cleaned_data.get('profissao')
                    questao.ano = form.cleaned_data['ano']
                    questao.revisada = True
                    questao.save()

                # Adicionar ao ChromaDB
                try:
                    chroma = ChromaManager()
                    metadata = {
                        'escola': questao.escola.nome,
                        'organizacao': questao.organizacao.nome,
                        'disciplina': questao.disciplina.nome,
                        'nivel_escolaridade': questao.nivel_escolaridade.nome,
                        'profissao': questao.profissao.nome if questao.profissao else '',
                        'ano': str(questao.ano),
                        'exame_id': str(exame.id),
                        'questao_id': str(questao.id)
                    }

                    chroma_id = chroma.add_question(
                        question_id=f"q_{questao.id}",
                        question_text=questao.pergunta_da_questao,
                        metadata=metadata
                    )
                    questao.chroma_id = chroma_id
                    questao.save(update_fields=['chroma_id'])
                except Exception as e:
                    print(f"Erro ao adicionar ao ChromaDB: {e}")

                questao_temp.processada = True
                questao_temp.save()

                action = 'criada' if created else 'atualizada'
                messages.success(request, f'Questão {questao.numero_questao} {action} com sucesso!')
                return redirect('admin_review_questions', exame_id=exame.id)

            except IntegrityError as e:
                messages.error(request, f'Erro de duplicação: {str(e)}. Tente novamente.')
                questao_temp.processada = True
                questao_temp.save()
                return redirect('admin_review_questions', exame_id=exame.id)
            except Exception as e:
                messages.error(request, f'Erro ao salvar questão: {str(e)}')
    else:
        initial_data = {
            'pergunta_da_questao': questao_temp.pergunta_extraida,
            'resposta_alternativa1': questao_temp.alternativas_extraidas.get('A', ''),
            'resposta_alternativa2': questao_temp.alternativas_extraidas.get('B', ''),
            'resposta_alternativa3': questao_temp.alternativas_extraidas.get('C', ''),
            'resposta_alternativa4': questao_temp.alternativas_extraidas.get('D', ''),
            'resposta_alternativa5': questao_temp.alternativas_extraidas.get('E', ''),
            'escola': exame.escola,
            'organizacao': exame.organizacao,
            'disciplina': exame.disciplina,
            'nivel_escolaridade': exame.nivel_escolaridade,
            'profissao': exame.profissao,
            'ano': exame.ano,
        }
        form = QuestaoReviewForm(initial=initial_data)

    context = {
        'exame': exame,
        'questao_temp': questao_temp,
        'form': form,
        'remaining_count': questoes_temp.count(),
        'has_image': bool(questao_temp.imagem_base64),
        'image_data': questao_temp.imagem_base64 if questao_temp.imagem_base64 else None,
    }
    return render(request, 'exams/admin/question_review.html', context)


@staff_member_required
def admin_dashboard(request):
    exames_pendentes = Exame.objects.filter(processado=False)
    exames_processados = Exame.objects.filter(processado=True)
    total_questoes = Questao.objects.filter(revisada=True).count()

    context = {
        'exames_pendentes': exames_pendentes,
        'exames_processados': exames_processados,
        'total_questoes': total_questoes,
    }
    return render(request, 'exams/admin/dashboard.html', context)


@staff_member_required
def admin_reset_exame(request, exame_id):
    """View para resetar um exame e permitir reprocessamento"""
    exame = get_object_or_404(Exame, id=exame_id)

    # Deletar questões temporárias
    QuestaoTemporaria.objects.filter(exame=exame).delete()

    # Deletar questões finais
    Questao.objects.filter(exame=exame).delete()

    # Resetar status do exame
    exame.processado = False
    exame.save()

    messages.success(request, f'Exame "{exame.titulo}" foi resetado. Você pode reprocessá-lo agora.')
    return redirect('admin_dashboard')
