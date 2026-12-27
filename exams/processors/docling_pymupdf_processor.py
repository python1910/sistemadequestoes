import os
import re
import base64
from io import BytesIO
import fitz  # PyMuPDF
from PIL import Image
from docling.document_converter import DocumentConverter
from .chroma_manager import ChromaManager


class DoclingPyMuPDFProcessor:
    def __init__(self):
        self.chroma = ChromaManager()
        self.converter = DocumentConverter()

    def extract_questions_from_pdf(self, pdf_path):
        print(f"[DOCLING+PyMuPDF] Processando PDF: {pdf_path}")

        try:
            print("[DOCLING+PyMuPDF] Etapa 1: Extraindo texto com Docling...")
            result = self.converter.convert(pdf_path)
            document = result.document
            full_text = document.export_to_markdown()

            print("[DOCLING+PyMuPDF] Etapa 2: Extraindo imagens com PyMuPDF...")
            doc = fitz.open(pdf_path)
            images = self._extract_images_pymupdf(doc)
            doc.close()

            questions = self._parse_questions_from_text(full_text, images)

            print(f"[DOCLING+PyMuPDF] Extraídas {len(questions)} questões")
            return questions

        except Exception as e:
            print(f"[DOCLING+PyMuPDF] Erro ao processar PDF: {e}")
            raise e

    def _extract_images_pymupdf(self, doc):
        images = []

        for page_num in range(len(doc)):
            page = doc[page_num]
            image_list = page.get_images(full=True)

            for img_index, img in enumerate(image_list):
                try:
                    xref = img[0]
                    base_image = doc.extract_image(xref)
                    image_bytes = base_image["image"]

                    img_pil = Image.open(BytesIO(image_bytes))

                    images.append({
                        'page': page_num + 1,
                        'index': img_index,
                        'image': img_pil
                    })
                except Exception as e:
                    print(f"[DOCLING+PyMuPDF] Erro ao extrair imagem: {e}")

        return images

    def _parse_questions_from_text(self, text, images):
        questions = []

        question_pattern = r'(?:QUESTÃO|Questão|questão|QUESTION|Question)\s*[:\-]?\s*(\d+)[.\s\-:]*(.+?)(?=(?:QUESTÃO|Questão|questão|QUESTION|Question)\s*[:\-]?\s*\d+|$)'

        matches = re.findall(question_pattern, text, re.DOTALL | re.IGNORECASE)

        if not matches:
            question_pattern_alt = r'(\d+)[.\)\-]\s*(.+?)(?=\d+[.\)\-]\s|$)'
            matches = re.findall(question_pattern_alt, text, re.DOTALL)

        for match in matches:
            question_num = int(match[0])
            question_content = match[1].strip()

            parsed = self._parse_question_content(question_content)

            if parsed['question'] and len(parsed['alternatives']) >= 4:
                image_base64 = None
                if images and question_num <= len(images):
                    try:
                        img_data = images[question_num - 1]
                        img = img_data['image']
                        buffered = BytesIO()
                        img.save(buffered, format="PNG")
                        image_base64 = base64.b64encode(buffered.getvalue()).decode()
                    except Exception as e:
                        print(f"[DOCLING+PyMuPDF] Erro ao codificar imagem: {e}")

                questions.append({
                    'numero': question_num,
                    'pergunta': parsed['question'],
                    'alternativas': parsed['alternatives'],
                    'imagem_base64': image_base64
                })

        return questions

    def _parse_question_content(self, content):
        alternatives_pattern = r'[(\[]?\s*([A-E])\s*[)\].\-:]\s*(.+?)(?=[(\[]?\s*[A-E]\s*[)\].\-:]|$)'

        alt_matches = re.findall(alternatives_pattern, content, re.DOTALL | re.IGNORECASE)

        alternatives = {}
        question_text = content

        if alt_matches:
            first_alt_match = re.search(r'[(\[]?\s*[A-E]\s*[)\].\-:]', content, re.IGNORECASE)
            if first_alt_match:
                question_text = content[:first_alt_match.start()].strip()

            for alt in alt_matches:
                letter = alt[0].upper()
                text = alt[1].strip()
                text = re.sub(r'\s+', ' ', text)
                alternatives[letter] = text

        return {
            'question': question_text,
            'alternatives': alternatives
        }

    def process_and_store(self, pdf_path, exame):
        questions = self.extract_questions_from_pdf(pdf_path)

        from exams.models import QuestaoTemporaria

        stored_count = 0
        for q in questions:
            QuestaoTemporaria.objects.create(
                exame=exame,
                numero_questao=q['numero'],
                pergunta_extraida=q['pergunta'],
                alternativas_extraidas=q['alternativas'],
                imagem_base64=q.get('imagem_base64'),
                metodo_processamento='docling_pymupdf'
            )
            stored_count += 1

        return stored_count
