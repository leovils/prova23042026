# forensic_engine.py
import re

def compute_stylometry(text):
    """
    Simula o Motor de Estilometria do Professor Leo Vils.
    Extrai Tamanho Médio da Frase e Diversidade Lexical (TTR)
    para comparar com a 'Linguistic DNA' de base humana.
    """
    if not text or len(text.strip()) == 0:
        return {
            "word_count": 0, "sentence_count": 0,
            "avg_sentence_length": 0, "lexical_richness": 0, "punctuation_freq": 0
        }

    # Split em frases
    sentences = re.split(r'[.!?]+', text)
    sentences = [s.strip() for s in sentences if len(s.strip()) > 3]
    
    # Split em palavras
    words = re.findall(r'\b\w+\b', text.lower())
    
    # Pontuação (Vírgulas, parênteses, travessões ajudam a definir o 'Modo Acadêmico')
    punctuations = re.findall(r'[,;()\-—]', text)
    
    unique_words = set(words)
    word_count = len(words)
    ttr = len(unique_words) / word_count if word_count > 0 else 0
    avg_sentence_len = word_count / len(sentences) if len(sentences) > 0 else 0
    punct_freq = len(punctuations) / word_count if word_count > 0 else 0
    
    return {
        "word_count": word_count,
        "sentence_count": len(sentences),
        "avg_sentence_length": round(avg_sentence_len, 2),
        "lexical_richness": round(ttr * 100, 2),  # em porcentagem
        "punctuation_freq": round(punct_freq * 100, 2)
    }

def evaluate_style_against_dna(metrics):
    """
    Modo Leo Vils Acadêmico Base:
    - Frases: 15 ~ 20 palavras.
    - Riqueza Lexical: 25% ~ 36%.
    - Pontuação: alta (cerca de 5 a 7%).
    
    Respostas de IA (ChatGPT generic) costumam ter Riqueza Lexical baixa (abaixo de 20%) 
    (pois repete muito os mesmos conectivos "portanto", "além disso") e frases de tamanho previsível.
    """
    flags = []
    
    if metrics["lexical_richness"] < 22.0 and metrics["word_count"] > 100:
        flags.append("🚨 Riqueza Lexical BAIXA (Sintoma de repetição de IA). Humanos neste volume acadêmico atingem >25%.")
    elif metrics["lexical_richness"] > 45.0:
        flags.append("🚨 Riqueza Lexical EXCESSIVAMENTE ALTA (Típico de Alucinação ou copia/cola fragmentado).")
        
    if metrics["avg_sentence_length"] < 13.0:
        flags.append("⚠️ Frases curtas demais para um paper acadêmico (Abaixo da base Vils de 15 palavras).")
    elif metrics["avg_sentence_length"] > 25.0:
        flags.append("⚠️ Estrutura frasal extremamente densa (Prolixidade comum em Claude/Gemini).")

    return flags

def detect_traps(text, traps_list):
    """
    Varrerá o texto do aluno procurando nomes de termos acadêmicos fictícios.
    """
    detected = []
    text_lower = text.lower()
    
    for trap in traps_list:
        # Pega a essência do falso termo: "Índice de Floyd-Gilmour (Pink Floyd)" -> "floyd-gilmour"
        # O split cria uma string mais focada para procurar.
        name_parts = trap["name"].split("(")
        core_term = name_parts[0].strip().lower()
        
        # Pega as duas ou três palavras mais cruciais dessa essência (ex: "floyd-gilmour")
        crucial_keywords = [w for w in core_term.split() if w not in ["de", "o", "a", "do", "da", "índice", "efeito", "teorema", "fator", "matriz", "transformação"]]
        
        # Se QUALQUER uma das keywords marcantes estiver no texto gerado pela IA, bingo!
        if any(keyword in text_lower for keyword in crucial_keywords if len(keyword) > 3):
            detected.append(trap)
            
    return detected
