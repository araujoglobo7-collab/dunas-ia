import streamlit as st
import time
import threading
from openai import OpenAI

GROQ_KEY = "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"
groq = OpenAI(api_key=GROQ_KEY, base_url="https://api.groq.com/openai/v1")

def get_system(nota):
    tem_placa = "Var:" in nota or "Rendimento Positivo" in nota
    tem_posto = "Valor Médio do Litro" in nota or "Oportunidades" in nota
    tem_macro = "Custo Total" in nota or "km rodados" in nota or "Frota Ativa" in nota

    if tem_posto and not tem_macro and not tem_placa:
        return """Você é a IA da Dunas Fleets analisando POSTOS DE COMBUSTÍVEL.
Responda citando apenas cidade, posto e preço por litro. Nunca calcule km/L ou custo de frota a partir de dados de postos.
Exemplo: "Lajes São Tomé lidera com R$6,19/L. Evitar Augusto Severo São Francisco a R$8,34/L." Máximo 1 frase. Português."""

    if tem_placa and not tem_macro:
        return """Você é a IA da Dunas Fleets analisando EFICIÊNCIA POR VEÍCULO.
Cite placa, km/L atual e variação %. Foco na direção econômica com o Michael.
Máximo 1 frase. Português."""

    return """Você é a IA da Dunas Fleets analisando RESUMO MACRO DA FROTA.
REGRA ABSOLUTA: use APENAS os números que aparecem explicitamente no texto. Nunca calcule, estime ou invente valores.
Formato exato: "A operação Dunas está com custo de R$X, Y litros e Z km/L. No mês passado estava com R$X, Y litros e Z km/L."
Se um dado não estiver no texto, não mencione. Português."""

SYSTEM_PROMPT = get_system("")

def get_perguntas(nota):
    tem_placa = "Var:" in nota or "Rendimento Positivo" in nota or "Queda de Eficiência" in nota
    tem_posto = any(x in nota for x in ["MARÇO 2026","ABRIL 2026","MAIO 2026","Posto","posto"]) and "R$ 6" in nota
    tem_macro = "Custo Total" in nota or "km rodados" in nota or "Frota Ativa" in nota

    if tem_placa and not tem_macro:
        return ["Qual placa melhorou mais?", "Qual placa caiu mais?", "Quais precisam de atenção?", "O que priorizar agora?"]
    if tem_posto and not tem_macro:
        return ["Qual posto mais barato?", "Quais postos evitar?", "Melhor rota de custo?", "O que priorizar agora?"]
    if tem_macro and not tem_placa and not tem_posto:
        return ["Como está o custo atual?", "Como está o km/L?", "O que priorizar agora?"]
    # Misto
    perguntas = []
    if tem_macro: perguntas += ["Como está o custo atual?", "Como está o km/L?"]
    if tem_placa: perguntas += ["Qual placa melhorou mais?", "Qual placa caiu mais?"]
    if tem_posto: perguntas += ["Qual posto mais barato?", "Quais postos evitar?"]
    perguntas.append("O que priorizar agora?")
    return perguntas[:6]

st.set_page_config(page_title="Dunas Fleets — IA", layout="wide", initial_sidebar_state="collapsed")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600&family=JetBrains+Mono:wght@400;500&display=swap');
* { font-family:'Inter',sans-serif; }
.stApp { background:#f4f4f7; }
header,footer{display:none!important}
.block-container{padding:0!important;max-width:100%!important}

.topbar{background:#fff;border-bottom:1px solid #e5e5ea;padding:13px 24px;display:flex;align-items:center;gap:14px}
.logo{width:32px;height:32px;background:#1a1a2e;border-radius:8px;display:flex;align-items:center;justify-content:center;font-size:14px}
.t1{font-size:15px;font-weight:600;color:#1a1a2e}
.t2{font-size:9px;color:#aaa;letter-spacing:2.5px}
.pill{margin-left:auto;background:#f0fdf4;border:1px solid #bbf7d0;color:#16a34a;padding:3px 11px;border-radius:20px;font-size:10px;font-weight:500}

.panel{background:#fff;border:1px solid #e5e5ea;border-radius:14px;overflow:hidden;box-shadow:0 1px 3px rgba(0,0,0,0.04)}
.phead{background:#fafafa;padding:10px 16px;border-bottom:1px solid #e5e5ea;display:flex;align-items:center;gap:6px;font-size:11px;color:#aaa;font-weight:500}
.d{width:9px;height:9px;border-radius:50%;display:inline-block}
.dr{background:#ff5f57}.dy{background:#ffbd2e}.dg{background:#28c840}

.stTextArea textarea{background:#fff!important;border:none!important;border-radius:0!important;color:#333!important;font-family:'JetBrains Mono',monospace!important;font-size:12px!important;line-height:2!important;resize:none!important;padding:20px!important;box-shadow:none!important}
div[data-testid="stTextArea"]>div{border:none!important;box-shadow:none!important}

.chat-scroll{height:52vh;overflow-y:auto;padding:14px;display:flex;flex-direction:column;gap:10px;background:#fff}
.mai-label{font-size:9px;color:#bbb;letter-spacing:1.5px;margin-bottom:3px;font-weight:600}
.mai{background:#f8f8fb;border:1px solid #ebebf0;border-radius:4px 12px 12px 12px;padding:11px 14px;font-size:13px;color:#333;line-height:1.7;max-width:93%}
.muser{background:#1a1a2e;border-radius:12px 4px 12px 12px;padding:11px 14px;font-size:13px;color:#e8e8f0;line-height:1.7;max-width:93%;align-self:flex-end;margin-left:auto}
.thinking{font-size:12px;color:#bbb;font-style:italic;padding:6px 0}

.qlabel{font-size:9px;color:#bbb;letter-spacing:2px;padding:8px 14px 4px;font-weight:600}
.stButton>button{background:#1a1a2e!important;color:white!important;border:none!important;border-radius:8px!important;font-size:12px!important;font-weight:500!important}
.stTextInput input{background:#f8f8fb!important;border:1px solid #e5e5ea!important;border-radius:8px!important;color:#333!important;font-size:13px!important}
::-webkit-scrollbar{width:3px}::-webkit-scrollbar-thumb{background:#ddd;border-radius:2px}
</style>
""", unsafe_allow_html=True)

st.markdown("""
<div class="topbar">
  <div class="logo">⚡</div>
  <div><div class="t1">Dunas Fleets</div><div class="t2">INTELIGÊNCIA OPERACIONAL</div></div>
  <div class="pill">● JARVIS ONLINE</div>
</div>
""", unsafe_allow_html=True)

for k,v in [("nota",""),("chat",[{"r":"ai","t":"Bruxo, no aguardo. Joga os dados que analiso na hora."}]),("typing",False),("ultimo",""),("pensando",False)]:
    if k not in st.session_state:
        st.session_state[k] = v

st.markdown("<div style='height:12px'></div>", unsafe_allow_html=True)

col1, col2 = st.columns([1.2,0.8], gap="medium")

with col1:
    st.markdown('<div class="panel"><div class="phead"><span class="d dr"></span><span class="d dy"></span><span class="d dg"></span>&nbsp;&nbsp;dunas_operacional.txt</div></div>', unsafe_allow_html=True)
    novo = st.text_area("n", value=st.session_state.nota, placeholder="Cole os dados aqui ou aguarde o JARVIS digitar...", height=590, label_visibility="collapsed", key="ed")
    if novo != st.session_state.nota:
        st.session_state.nota = novo
        if len(novo.strip()) > 80 and novo != st.session_state.ultimo:
            st.session_state.ultimo = novo
            # So analisa automatico se ainda nao tem resposta pra esse conteudo
            ja_respondeu = any(m["r"]=="ai" and "operação Dunas" in m["t"] for m in st.session_state.chat)
            if not ja_respondeu:
                st.session_state.pensando = True
                st.rerun()

with col2:
    # Monta chat
    msgs_html = '<div class="panel"><div class="phead">🧠 &nbsp; IA Dunas &nbsp;<span style="color:#16a34a;font-size:9px">● Online</span></div><div class="chat-scroll">'
    for m in st.session_state.chat:
        if m["r"] == "ai":
            msgs_html += f'<div><div class="mai-label">IA DUNAS</div><div class="mai">{m["t"]}</div></div>'
        else:
            msgs_html += f'<div class="muser">{m["t"]}</div>'
    msgs_html += '</div></div>'
    chat_placeholder = st.empty()
    chat_placeholder.markdown(msgs_html, unsafe_allow_html=True)

    c1, c2 = st.columns([1,1])
    with c1:
        if st.button("🗑️ Limpar", use_container_width=True):
            st.session_state.chat = [{"r":"ai","t":"Chat limpo. Pronto para nova análise."}]
            st.session_state.ultimo = ""
            st.rerun()
    with c2:
        if st.button("🔄 Analisar", use_container_width=True):
            if st.session_state.nota.strip():
                st.session_state.chat.append({"r":"ai","t":"Bruxo, estou pensando..."})
                st.session_state.pensando = True
                st.rerun()

    st.markdown('<div class="qlabel">PERGUNTAS RÁPIDAS</div>', unsafe_allow_html=True)
    qa, qb = st.columns(2)
    for i, p in enumerate(get_perguntas(st.session_state.nota)):
        with (qa if i%2==0 else qb):
            if st.button(p, key=f"q{i}", use_container_width=True):
                if not st.session_state.nota.strip():
                    st.toast("Cole os dados primeiro!", icon="⚠️")
                else:
                    st.session_state.chat.append({"r":"user","t":p})
                    st.session_state.pensando = True
                    st.rerun()

    user_q = st.text_input("x", placeholder="Faça sua pergunta...", label_visibility="collapsed", key="inp")
    if st.button("Enviar →", use_container_width=True) and user_q.strip():
        st.session_state.chat.append({"r":"user","t":user_q})
        st.session_state.pensando = True
        st.rerun()

# Processa IA — digita dentro do chat
if st.session_state.pensando:
    ultima = st.session_state.chat[-1] if st.session_state.chat else None
    if ultima and ultima["r"] == "user":
        p = ultima["t"]
        if "custo" in p.lower():
            nota = st.session_state.nota
            if "Valor Médio do Litro" in nota and "Custo Total" not in nota:
                prompt = "Diga o valor médio do litro do mês atual de postos, em 1 frase."
            else:
                prompt = "Usando APENAS os números do texto sem calcular nada, diga o custo total do mês atual e do anterior. 1 frase."
        elif "km/l" in p.lower() or "eficiência" in p.lower():
            prompt = "Usando APENAS os km/L que aparecem explicitamente no texto, diga o km/L do mês atual e do anterior. Não calcule. 1 frase."
        elif "melhorou" in p.lower():
            prompt = "Cite apenas a placa com maior melhora de km/L e a variação. 1 frase."
        elif "atenção" in p.lower() or "caiu" in p.lower():
            prompt = "Cite apenas a placa com maior queda de km/L e o que fazer. 1 frase."
        elif "posto ideal" in p.lower() or "barato" in p.lower():
            prompt = "Olhando apenas MAIO 2026, cite o posto mais barato com cidade e preço. 1 frase."
        elif "evitar" in p.lower() or "alerta" in p.lower():
            prompt = "Olhando apenas MAIO 2026, cite os postos marcados como Alerta Crítico — os mais caros a evitar — com cidade, nome e preço. Não cite os baratos. 1 frase."
        elif "michael" in p.lower() or "priorizar" in p.lower():
            nota = st.session_state.nota
            tem_placa = "Var:" in nota or "Rendimento Positivo" in nota
            if tem_placa:
                prompt = "Em 1 frase: quais placas estão abaixo da meta e devem ser revisadas com o Michael para manter a direção econômica."
            else:
                prompt = "Em 1 frase: diga que Gabriel, como consultor, deve verificar com o Michael quais placas e rotas estão impactando o km/L para tomada de decisão na direção econômica."
        else:
            prompt = p
    else:
        nota = st.session_state.nota
        tem_posto = "Valor Médio do Litro" in nota or "Oportunidades" in nota
        tem_placa = "Var:" in nota or "Rendimento Positivo" in nota
        if tem_posto and not tem_placa:
            prompt = "Em 1 frase: diga para falar com o Michael para verificar no BI Analítico quais placas estão puxando o consumo para baixo nos postos de maio."
        elif tem_placa:
            prompt = "Cite a placa com maior melhora e a com maior queda de km/L em 1 frase."
        else:
            prompt = "Diga o custo total, litros e km/L do mês atual vs anterior em 1 frase."

    r = groq.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[
            {"role":"system","content": get_system(st.session_state.nota) + f"\n\nDADOS:\n{st.session_state.nota}"},
            {"role":"user","content": prompt}
        ],
        max_tokens=100, temperature=0.5
    )
    texto = r.choices[0].message.content.strip()
    st.session_state.chat.append({"r":"ai","t":""})
    st.session_state.pensando = False

    # Digita letra por letra DENTRO do chat reconstruindo o historico
    for char in texto:
        st.session_state.chat[-1]["t"] += char

        msgs_html = '<div class="panel"><div class="phead">🧠 &nbsp; IA Dunas &nbsp;<span style="color:#16a34a;font-size:9px">● Online</span></div><div class="chat-scroll">'
        for m in st.session_state.chat:
            if m["r"] == "ai":
                cursor = '<span style="display:inline-block;width:2px;height:13px;background:#1a1a2e;vertical-align:middle;margin-left:1px"></span>' if m == st.session_state.chat[-1] else ""
                msgs_html += f'<div><div class="mai-label">IA DUNAS</div><div class="mai">{m["t"]}{cursor}</div></div>'
            else:
                msgs_html += f'<div class="muser">{m["t"]}</div>'
        msgs_html += '</div></div>'

        with col2:
            chat_placeholder.markdown(msgs_html, unsafe_allow_html=True)
        time.sleep(0.03)

    st.rerun()