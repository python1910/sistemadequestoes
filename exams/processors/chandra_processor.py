import os
import re
import base64
from io import BytesIO
from PIL import Image
from chandra import Chandra
from .chroma_manager import ChromaManager


class ChandraProcessor:
    def __init__(self):
        self.chroma = ChromaManager()
        self.chandra = Chandra()

    def extract_questions_from_pdf(self, pdf_path):
        print(f"[CHANDRA] Processando PDF: {pdf_path}")

        try:
            result = self.chandra.process(pdf_path)
            extracted_questions = []

            if hasattr(result, 'pages'):
                full_text = ""
                images = []

                for page in result.pages:
                    if hasattr(page, 'text'):
                        full_text += page.text + "\n"
                    if hasattr(page, 'images'):
                        for img in page.images:
                            images.append(img)

                questions = self._parse_questions_from_text(full_text, images)
                extracted_questions.extend(questions)

            elif hasattr(result, 'text'):
                questions = self._parse_questions_from_text(result.text, [])
                extracted_questions.extend(questions)

            print(f"[CHANDRA] Extraídas {len(extracted_questions)} questões")
            return extracted_questions

        except Exception as e:
            print(f"[CHANDRA] Erro ao processar PDF: {e}")
            raise e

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
                        img = images[question_num - 1]
                        buffered = BytesIO()
                        if isinstance(img, Image.Image):
                            img.save(buffered, format="PNG")
                            image_base64 = base64.b64encode(buffered.getvalue()).decode()
                    except Exception as e:
                        print(f"[CHANDRA] Erro ao processar imagem: {e}")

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
                metodo_processamento='chandra'
            )
            stored_count += 1

        return stored_count
