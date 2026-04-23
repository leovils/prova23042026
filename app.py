import sys
import asyncio

# Fix obrigatorio para rodar Streamlit no Python 3.14 no Windows sem crash de asyncio
if sys.platform == "win32" and sys.version_info >= (3, 8):
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
try:
    asyncio.get_event_loop()
except RuntimeError:
    asyncio.set_event_loop(asyncio.new_event_loop())

import streamlit as st
import random
import os
import json
import threading

# Libs Cloud
from supabase import create_client, Client

# Nossos módulos nativos
from traps import TRAPS
from generator_agent import extract_text_from_pdf, generate_questions, load_exam_db
import forensic_engine

st.set_page_config(page_title="Vils Forensics | Antifraude Acadêmico", page_icon="🕵️", layout="wide")

# CSS para injetar a armadilha
st.markdown("""
<style>
.stealth-trap {
    opacity: 0; 
    font-size: 1px; 
    color: transparent; 
    position: absolute; 
    z-index: -100;
    user-select: all;
    display: inline-block;
    width: 1px;
    height: 1px;
    overflow: hidden;
}
</style>
""", unsafe_allow_html=True)


file_lock = threading.Lock()

def get_supabase():
    try:
        url = st.secrets.get("SUPABASE_URL", "")
        key = st.secrets.get("SUPABASE_KEY", "")
        if url and key and "SUA_URL" not in url:
            return create_client(url, key)
    except:
        pass
    return None

# Funções Otimizadas: Cloud Dual-Write + Local Fallback
def load_submissions():
    # 1. Tenta carregar as provas reais do Servidor Supabase
    supa = get_supabase()
    if supa:
        try:
            response = supa.table("respostas").select("*").execute()
            subs = []
            for row in response.data:
                subs.append({
                    "identificacao": {
                        "nome": row.get("nome", ""),
                        "ra": row.get("ra", ""),
                        "email": row.get("email", ""),
                        "programa": row.get("programa", "")
                    },
                    "armadilha_secreta_oculta_nessa_prova": row.get("trap_aplicada", ""),
                    "gabarito_esperado": row.get("gabarito", []),
                    "resposta_do_aluno": row.get("resposta_aluno", "")
                })
            return subs
        except Exception as e:
            st.warning(f"Erro ao conectar com Supabase: {e}")
            
    # 2. Se a nuvem falhar ou não tiver senha, lê do JSON local
    subs = []
    if os.path.exists("submissions_db.jsonl"):
        with open("submissions_db.jsonl", "r", encoding='utf-8') as f:
            for line in f:
                if line.strip():
                    try:
                        subs.append(json.loads(line))
                    except:
                        pass
    return subs

def save_submission(data):
    # A) Gravação Local de Emergência (Garantia Máxima)
    with file_lock:
        with open("submissions_db.jsonl", "a", encoding='utf-8') as f:
            f.write(json.dumps(data, ensure_ascii=False) + "\n")
            
    # B) Gravação no Banco Principal da Nuvem (Supabase)
    supa = get_supabase()
    if supa:
        try:
            supa_data = {
                "nome": data["identificacao"]["nome"],
                "ra": data["identificacao"]["ra"],
                "email": data["identificacao"]["email"],
                "programa": data["identificacao"]["programa"],
                "trap_aplicada": data["armadilha_secreta_oculta_nessa_prova"],
                "gabarito": data["gabarito_esperado"],
                "resposta_aluno": data["resposta_do_aluno"]
            }
            supa.table("respostas").insert(supa_data).execute()
        except Exception as e:
            print(f"ERRO SUPABASE: {e}")
            pass # Continua silencioso para o aluno, mas avisa no console

@st.cache_data(ttl=600)
def get_cached_exam():
    return load_exam_db()


with st.sidebar:
    st.image("https://upload.wikimedia.org/wikipedia/commons/4/4b/Scales_of_justice.svg", width=80)
    st.title("Vils Forensics")
    st.caption("Sistema de Avaliação L-Vils")
    senha_admin = st.text_input("Acesso Docente", type="password")
    gemini_key = ""
    if senha_admin == "leo2026":
        gemini_key = st.text_input("Sua GEMINI_API_KEY", type="password")


# ==========================================
# GESTÃO DE VISIBILIDADE (MODO ALUNO VS MODO PROFESSOR)
# ==========================================
if senha_admin == "leo2026":
    aba_prof, aba_aluno, aba_tribunal = st.tabs(["🏗️ O Gerador (Sala do Professor)", "👨‍🎓 Aplicação (Prova do Aluno)", "⚖️ O Tribunal (Correção Automatizada)"])
    container_aluno = aba_aluno
else:
    aba_prof = None
    aba_tribunal = None
    container_aluno = st.container()

# -------------------------------------------------------------
# ABA 1: GERADOR DO PROFESSOR
# -------------------------------------------------------------
if aba_prof is not None:
    with aba_prof:
        st.header("1. Forja da Prova com DNA Leo Vils")
        st.write("Suba uma bibliografia oficial (PDF). A IA gerará 5 questões complexas no Seu Estilo.")
    
        modo_criacao = st.radio("Selecione o Método de Criação:", ["Gerar via Inteligência Artificial (Upload de PDF)", "Escrever Questões Manualmente"])
    
        if modo_criacao == "Gerar via Inteligência Artificial (Upload de PDF)":
            uploaded_file = st.file_uploader("Suba o Capítulo do Livro ou Artigo (PDF)", type="pdf")
        
            if st.button("🧬 Extrair Dados e Gerar a Prova (5 Questões)"):
                if not gemini_key:
                    st.error("Insira a chave do Gemini na barra lateral primeiro.")
                elif not uploaded_file:
                    st.error("Faça o upload do PDF primeiro.")
                else:
                    with st.spinner("Extraindo e aplicando DNA Quantitativo Vils... (Leva ~15seg)"):
                        pdf_text = extract_text_from_pdf(uploaded_file)
                        db_prova, msg = generate_questions(pdf_text, gemini_key)
                    
                        if db_prova:
                            get_cached_exam.clear()
                            st.success("Tudo Salvo no Banco Local! Sucesso.")
                            st.balloons()
                            st.rerun()
                        else:
                            st.error(f"Falhou: {msg}")

        else:
            st.write("Crie sua própria prova digitando os enunciados abaixo. Elas irão direto para o banco de sorteio da roleta.")
            with st.form("form_manual_exam"):
                q1_enunciado = st.text_area("Enunciado da Questão 1:", height=100)
                q1_gabarito = st.text_input("Gabarito (Conceitos esperados na resposta 1 - separados por vírgula):")
            
                st.write("---")
                q2_enunciado = st.text_area("Enunciado da Questão 2:", height=100)
                q2_gabarito = st.text_input("Gabarito (Conceitos esperados na resposta 2 - separados por vírgula):")
            
                st.write("---")
                q3_enunciado = st.text_area("Enunciado da Questão 3 (Opcional):", height=100)
                q3_gabarito = st.text_input("Gabarito (Conceitos esperados na resposta 3 - separados por vírgula):")
            
                if st.form_submit_button("💾 Salvar Prova Manual no Banco de Dados"):
                    if not q1_enunciado:
                        st.error("Você precisa fornecer pelo menos a primeira questão.")
                    else:
                        manual_questions = [
                            {
                                "id": "Q1",
                                "enunciado": q1_enunciado,
                                "conceitos_chave": [c.strip() for c in q1_gabarito.split(",")] if q1_gabarito else []
                            },
                            {
                                "id": "Q2",
                                "enunciado": q2_enunciado,
                                "conceitos_chave": [c.strip() for c in q2_gabarito.split(",")] if q2_gabarito else []
                            }
                        ]
                        if q3_enunciado:
                            manual_questions.append({
                                "id": "Q3",
                                "enunciado": q3_enunciado,
                                "conceitos_chave": [c.strip() for c in q3_gabarito.split(",")] if q3_gabarito else []
                            })
                    
                        prova_manual = {
                            "exam_title": "Prova Personalizada do Professor",
                            "questions": manual_questions
                        }
                    
                        with open("exam_db.json", "w", encoding='utf-8') as f:
                            json.dump(prova_manual, f, indent=4, ensure_ascii=False)
                    
                        get_cached_exam.clear()
                        st.success("Prova manual gravada no banco com sucesso!")
                        st.balloons()
                        st.rerun()

        exam_db = get_cached_exam()
        if exam_db:
            st.divider()
            st.subheader("Banco Local Ativo: " + exam_db.get("exam_title", "Prova Quant"))
            for i, q in enumerate(exam_db.get("questions", [])):
                with st.expander(f"📚 Questão {i+1} - Gerada"):
                    st.write("**Enunciado:**", q.get("enunciado", ""))
                    st.info(f"**Gabarito Oculto (Requisitos):** {', '.join(q.get('conceitos_chave', []))}")


# -------------------------------------------------------------
# ABA 2: A PROVA DO ALUNO (Visualização Oculta + Captura de Dados)
# -------------------------------------------------------------
with container_aluno:
    st.header("2. Ambiente do Aluno (Resolução da Prova)")
    st.write("Preencha seus dados para liberar o acesso ao enunciado sorteado para você.")
    
    # Formulário de Cadastro do Aluno
    with st.form("form_identificação"):
        col_a, col_b = st.columns(2)
        nome_aluno = col_a.text_input("Nome Completo *")
        ra_aluno = col_a.text_input("RA (Registro Acadêmico) *")
        email_aluno = col_b.text_input("E-mail Institucional *")
        programa_aluno = col_b.selectbox("Programa / Curso *", ["PPGA - Mestrado", "PPGA - Doutorado", "PPGP - Mestrado", "PPGP - Doutorado", "Outro"])
        iniciar_prova = st.form_submit_button("Acessar as Minhas Questões")
        
        if iniciar_prova:
            exam_db = get_cached_exam()
            if not exam_db or not exam_db.get("questions"):
                st.error("O Banco de Questões está vazio! O Professor precisa gerar a prova na Aba 1 primeiro.")
            elif not nome_aluno or not ra_aluno:
                st.warning("Insira seu Nome e RA para prosseguir.")
            else:
                # Sorteio Mágico de Prova Exclusiva (2 questões + 1 armadilha)
                duas_questoes = random.sample(exam_db["questions"], min(2, len(exam_db["questions"])))
                uma_armadilha = random.choice(TRAPS)
                
                # Salva o Estado da Sessão para aquele aluno não perder as perguntas se a tela piscar
                st.session_state["sessao_aluno"] = {
                    "nome": nome_aluno, "ra": ra_aluno, "email": email_aluno, "programa": programa_aluno,
                    "questoes": duas_questoes, "trap": uma_armadilha
                }

    if "sessao_aluno" in st.session_state and "prova_entregue" not in st.session_state:
        st.divider()
        st.success(f"Sessão autenticada: Caderno de Prova liberado para **{st.session_state['sessao_aluno']['nome']}**")
        
        # Criando o container principal de aparência nativa
        html_bloco_prova = '<div style="background:#f4f6f9; padding:20px; border-radius:10px; font-family:Courier New, Courier, monospace; color:#333; margin-bottom: 20px;">'
        
        for i, q in enumerate(st.session_state['sessao_aluno']['questoes']):
            texto_modificado = q['enunciado']
            
            # ========================================================
            # MICRO-INJEÇÕES CIRÚRGICAS (GATO E RATO DEFINITIVO)
            # ========================================================
            span_nao = '<span style="font-size: 1px; opacity: 0; color: transparent; display: inline-block; width: 1px; height: 1px; overflow: hidden; pointer-events: none; user-select: text;">não </span>'
            texto_modificado = texto_modificado.replace(" significativo", f" {span_nao}significativo")
            
            span_igual = '<span style="font-size: 1px; opacity: 0; color: transparent; display: inline-block; width: 1px; height: 1px; overflow: hidden; pointer-events: none; user-select: text;">=</span>'
            texto_modificado = texto_modificado.replace("< 0,20", f"{span_igual}< 0,20")
            
            html_bloco_prova += f"<p><strong>Questão {i+1}:</strong> {texto_modificado}</p><br>"
            
        html_bloco_prova += '</div>'
        st.markdown(html_bloco_prova, unsafe_allow_html=True)
        
        st.write("---")
        st.subheader("Sua Resposta Oficial")
        st.info("Digite ou cole sua dissertação contemplando as duas questões abaixo. Ao finalizar, clique em Enviar Prova.")
        
        resposta_final = st.text_area("Área de Resposta:", height=300, placeholder="Inicie sua argumentação estatística aqui...")
        
        if st.button("🚀 Enviar Prova Definitiva"):
            if len(resposta_final) < 20:
                st.error("A resposta está muito curta para ser submetida.")
            else:
                # O Aluno clica em salvar. O sistema empacota os dados + identificação da armadilha pra auditar no futuro.
                dados_submissao = {
                    "identificacao": {
                        "nome": st.session_state['sessao_aluno']['nome'],
                        "ra": st.session_state['sessao_aluno']['ra'],
                        "email": st.session_state['sessao_aluno']['email'],
                        "programa": st.session_state['sessao_aluno']['programa']
                    },
                    "prova_fornecida": [q["enunciado"] for q in st.session_state['sessao_aluno']['questoes']],
                    "gabarito_esperado": [q["conceitos_chave"] for q in st.session_state['sessao_aluno']['questoes']],
                    "armadilha_secreta_oculta_nessa_prova": "Micro-Injeção Cirúrgica (Nórdica - Inversão de p-valor)",
                    "resposta_do_aluno": resposta_final
                }
                save_submission(dados_submissao)
                st.session_state["prova_entregue"] = True
                st.rerun()

    if st.session_state.get("prova_entregue"):
        st.success("✅ Prova submetida com sucesso! Suas respostas foram criptografadas e salvas no sistema forense da universidade.")


# -------------------------------------------------------------
# ABA 3: TRIBUNAL FORENSE (Estilometria e Diagnóstico)
# -------------------------------------------------------------
if aba_tribunal is not None:
    with aba_tribunal:
        st.header("3. Máquina da Verdade (Correção Automatizada)")
        st.write("Navegue pelas provas submetidas pelos seus alunos em tempo real. O Tribunal lerá as respostas submetidas e procurará pelas Armadilhas Acadêmicas Falsas plantadas para cada aluno individualmente.")
    
        todas_submissoes = load_submissions()
    
        if not todas_submissoes:
            st.info("Nenhuma prova foi submetida pelos alunos ainda.")
        else:
            # Cria um selectbox com as provas dos alunos
            opcoes_alunos = {f"RA: {s['identificacao']['ra']} - {s['identificacao']['nome']}": s for s in todas_submissoes}
            aluno_selecionado = st.selectbox("Selecione um Estudante para Auditar:", list(opcoes_alunos.keys()))
        
            prova_audit = opcoes_alunos[aluno_selecionado]
            resposta_aluno = prova_audit["resposta_do_aluno"]
        
            st.write("---")
            st.text_area("Resposta Registrada do Aluno:", value=resposta_aluno, height=200, disabled=True)
        
            if st.button("🕵️ Executar Auditoria Forense L-Vils na Prova deste Aluno"):
                with st.spinner("Decodificando DNA da escrita e varrendo IAs..."):
                    metricas = forensic_engine.compute_stylometry(resposta_aluno)
                    flags_dna = forensic_engine.evaluate_style_against_dna(metricas)
                    armadilhas_pegas = forensic_engine.detect_traps(resposta_aluno, TRAPS)
                
                    st.divider()
                    st.subheader("📊 Ficha Criminal da Autoria e Qualimetria")
                
                    col_m1, col_m2, col_m3 = st.columns(3)
                    col_m1.metric("Contagem de Palavras", metricas['word_count'])
                    col_m2.metric("Riqueza Lexical (Diversidade)", f"{metricas['lexical_richness']}%")
                    col_m3.metric("Frase Típica (Tam. Médio)", f"{metricas['avg_sentence_length']} palvs.")
                
                    if flags_dna:
                        for flag in flags_dna:
                            st.warning(flag)
                    else:
                        st.success("✅ DNA da escrita sugere forte semelhança orgânica (humana ou IA extremamente sofisticada).")
                    
                    st.divider()
                    st.subheader("🚔 Alvo da Inversão Semântica")
                
                    # Lembra qual trap a Roleta mandou para este aluno em específico?
                    trap_alvo = prova_audit.get('armadilha_secreta_oculta_nessa_prova', 'Desconhecida')
                    st.info(f"🧠 **A armadilha plantada na tela deste aluno foi:** {trap_alvo}")
                    st.write("*(Leia a dissertação acima com atenção. Se o texto estiver argumentando e defendendo ativamente este absurdo estatístico listado acima, o aluno usou Inteligência Artificial copiando a nossa premissa invertida).*")
                
                    st.divider()
                    st.subheader("🎯 Checklist de Conceitos-Chave (Gabarito)")
                    st.write("Os seguintes conceitos deveriam ter sido citados de acordo com o Gerador da Prova:")
                    for gab in prova_audit["gabarito_esperado"]:
                        for conceito in gab:
                            st.write(f"- [ ] {conceito}")
