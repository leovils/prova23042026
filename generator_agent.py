import os
import json
import PyPDF2
from google import genai
from google.genai import types

def extract_text_from_pdf(pdf_file):
    """Extrai texto cru de um PDF binário carregado via Streamlit."""
    text = ""
    try:
        reader = PyPDF2.PdfReader(pdf_file)
        for page in reader.pages:
            text += page.extract_text() + "\n"
    except Exception as e:
        print(f"Erro na extração PDF: {e}")
    
    # Retorna as primeiras ~4000 palavras para não estourar contexto barato
    return text[:25000]

def generate_questions(pdf_text, api_key):
    """
    Recebe o texto base e injeta o DNA do Leo Vils para 
    obrigar a IA a criar 5 questões estatísticas complexas e o respectivo Gabarito-Chave.
    """
    if not api_key:
        return None, "ERRO: Gemini API Key ausente."

    # Inicializa o cliente novo SDK
    client = genai.Client(api_key=api_key)

    LEO_VILS_DNA = """
    VOCÊ É LEO VILS, PROFESSOR SÊNIOR DE MÉTODOS QUANTITATIVOS EM PÓS-GRADUAÇÃO.
    Seu DNA Acadêmico: 
    - Foco em validade empírica e aplicações corporativas tangíveis (sem achismos).
    - Linguagem formal, estruturada e levemente cética com 'padrões perfeitos'.
    - Uso de métricas precisas: Variância, Multicolinearidade, Riqueza do Modelo, VIF, Distância de Mahalanobis.
    
    Sua Tarefa Pedagógica:
    1. Leia o Resumo Bibliográfico fornecido no final deste prompt.
    2. Com base nele, elabore EXATAMENTE 5 questões dissertativas de alto nível para uma prova final (P2). 
    3. Para cada questão, gere também os "Conceitos-Chave (Gabarito Oculto)" que você exigiria que o aluno respondesse na correção forense.
    4. GERE A RESPOSTA EM FORMATO JSON ABSOLUTO (SEM MARCADORES MARKDOWN OU TEXTO EXTRA).
    
    A estrutura do JSON obrigatória:
    {
      "exam_title": "Avaliação Baseada no PDF",
      "questions": [
         {
            "id": "Q1",
            "enunciado": "A questão densa e contextualizada criada...",
            "conceitos_chave": ["VIF", "Sobreposição de Variância", "Tolerância"]
         }
         ... [Até a Q5]
      ]
    }
    """

    prompt = f"{LEO_VILS_DNA}\n\n[RESUMO BIBLIOGRÁFICO DO ARQUIVO]:\n{pdf_text}\n\nPOR FAVOR, GERE O JSON DAS 5 QUESTÕES AGORA:"

    try:
        # Configução para retornar JSON (Schema explícito não é 100% necessário se instruído fortemente, mas response_mime_type ajuda no 2.5)
        response = client.models.generate_content(
            model='gemini-2.5-flash',
            contents=prompt,
            config=types.GenerateContentConfig(
                temperature=0.7,
                response_mime_type="application/json",
            )
        )
        
        # Pega a string JSON do Gemini
        json_data = response.text
        
        # Faz parse seguro
        prova_gerada = json.loads(json_data)
        
        # Salva o resultado num BD em arquivo local
        with open("exam_db.json", "w", encoding='utf-8') as f:
            json.dump(prova_gerada, f, indent=4, ensure_ascii=False)
            
        return prova_gerada, "Sucesso"

    except Exception as e:
        return None, f"Erro Fatal na Geração LLM: {str(e)}"

def load_exam_db():
    if os.path.exists("exam_db.json"):
        with open("exam_db.json", "r", encoding='utf-8') as f:
            return json.load(f)
    return None
