#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Agente Chef Tino — v2.0
Novas funcionalidades:
  - Memória persistente de pratos selecionados (JSON)
  - Análise nutricional e de equilíbrio da dieta
  - Relatório interno de saúde alimentar
  - Recomendações inteligentes baseadas no histórico
  - Sistema de aprendizado com receitas mais escolhidas
"""

import os, json, urllib.parse
from datetime import datetime
from collections import Counter
from dotenv import load_dotenv
from flask import Flask, render_template, request, jsonify
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

load_dotenv()
app = Flask(__name__)

MEMORIA_PATH = 'memoria_chef.json'


# ============================================================================
# MEMÓRIA PERSISTENTE
# ============================================================================

def carregar_memoria() -> dict:
    """Carrega o histórico de pratos do arquivo JSON."""
    if os.path.exists(MEMORIA_PATH):
        with open(MEMORIA_PATH, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {
        "historico": [],        # lista de pratos selecionados
        "contagem": {},         # nome_receita -> quantidade de vezes escolhida
        "grupos_alimentares": { # contagem por grupo
            "proteinas_vermelhas": 0,
            "proteinas_brancas": 0,
            "frutos_do_mar": 0,
            "vegetariano": 0,
            "massa_carboidrato": 0,
            "outros": 0
        }
    }

def salvar_memoria(memoria: dict):
    """Persiste o histórico de pratos no arquivo JSON."""
    with open(MEMORIA_PATH, 'w', encoding='utf-8') as f:
        json.dump(memoria, f, ensure_ascii=False, indent=2)

def classificar_grupo(nome: str) -> str:
    """Classifica a receita em um grupo alimentar."""
    nome_lower = nome.lower()
    if any(p in nome_lower for p in ['picanha','costela','fraldinha','carne','bife','alcatra','maminha','contrafilé','linguiça','bacon']):
        return 'proteinas_vermelhas'
    if any(p in nome_lower for p in ['frango','peru','pato','chester','chester']):
        return 'proteinas_brancas'
    if any(p in nome_lower for p in ['peixe','salmão','atum','tilápia','camarão','lagosta','lula','polvo','mariscos']):
        return 'frutos_do_mar'
    if any(p in nome_lower for p in ['vegano','vegetariano','legume','berinjela','cogumelo','tofu','grão','feijão','lentilha']):
        return 'vegetariano'
    if any(p in nome_lower for p in ['massa','macarrão','risoto','arroz','nhoque','lasanha','pizza']):
        return 'massa_carboidrato'
    return 'outros'

def registrar_prato(nome: str, desejo: str):
    """Registra um prato selecionado na memória."""
    memoria = carregar_memoria()
    grupo = classificar_grupo(nome)
    entrada = {
        "nome": nome,
        "desejo_original": desejo,
        "grupo": grupo,
        "data": datetime.now().strftime("%d/%m/%Y %H:%M")
    }
    memoria["historico"].append(entrada)
    memoria["contagem"][nome] = memoria["contagem"].get(nome, 0) + 1
    memoria["grupos_alimentares"][grupo] += 1
    salvar_memoria(memoria)
    return memoria


# ============================================================================
# UTILITÁRIOS — IMAGEM E LINKS
# ============================================================================

def gerar_url_imagem(nome_receita: str, indice: int = 0) -> str:
    traducoes = {
        'picanha':'picanha beef grilled','frango':'grilled chicken',
        'peixe':'grilled fish','costela':'beef ribs bbq',
        'camarão':'shrimp prawns','porco':'pork roast',
        'salmão':'salmon fillet','fraldinha':'beef flank steak',
        'linguiça':'sausage grilled','carneiro':'lamb roast',
        'atum':'tuna steak','tilápia':'tilapia fish',
        'macarrão':'pasta dish','massa':'pasta italian',
        'risoto':'risotto','vegetariano':'vegetarian food',
        'legumes':'roasted vegetables','assado':'roast meat oven',
        'grelhado':'grilled meat','churrasco':'barbecue bbq',
    }
    query = 'delicious food meal'
    for pt, en in traducoes.items():
        if pt in nome_receita.lower(): query = en; break
    seed = abs(hash(nome_receita + str(indice))) % 1000
    return f"https://source.unsplash.com/600x400/?{urllib.parse.quote(query)}&sig={seed}"

def gerar_url_youtube(nome: str) -> str:
    return f"https://www.youtube.com/results?search_query={urllib.parse.quote('receita '+nome+' passo a passo')}"

def gerar_url_google(nome: str) -> str:
    return f"https://www.google.com/search?q={urllib.parse.quote('receita '+nome)}&tbm=isch"


# ============================================================================
# AGENTE CHEF RITA
# ============================================================================

class AgenteChefTino:

    PERSONALIDADE = """
    Você é a Chef Tino, uma cozinheira brasileira apaixonada e carismática,
    apaixonado por culinária brasileira. Usa linguagem calorosa ("gente", "olha
    que coisa linda"), valoriza ingredientes frescos, explica técnicas de forma
    acessível, harmoniza com bebidas e nunca desperdiça nada.
    """

    def __init__(self):
        self.llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash", temperature=0.8)
        self.llm_analitico = ChatGoogleGenerativeAI(model="gemini-2.5-flash", temperature=0.3)

    def _limpar_json(self, texto: str) -> str:
        texto = texto.strip()
        if texto.startswith("```"):
            texto = texto.split("```")[1]
            if texto.startswith("json"): texto = texto[4:]
        return texto.strip()

    # ── Sugestões básicas ──────────────────────────────────────
    def sugerir_receitas(self, desejo: str) -> dict:
        prompt = ChatPromptTemplate.from_template("""
        {personalidade}
        O usuário quer comer: "{desejo}"
        Gere EXATAMENTE 4 sugestões criativas e diferentes.
        Responda APENAS JSON válido sem markdown:
        {{"sugestoes":[
          {{"id":1,"nome":"Nome","descricao":"2 linhas sedutoras","tempo":"45 min","dificuldade":"Fácil","emoji":"🥩"}},
          {{"id":2,"nome":"Nome","descricao":"2 linhas sedutoras","tempo":"1h","dificuldade":"Médio","emoji":"🍖"}},
          {{"id":3,"nome":"Nome","descricao":"2 linhas sedutoras","tempo":"30 min","dificuldade":"Fácil","emoji":"🔥"}},
          {{"id":4,"nome":"Nome","descricao":"2 linhas sedutoras","tempo":"2h","dificuldade":"Avançado","emoji":"⭐"}}
        ]}}
        """)
        chain = prompt | self.llm | StrOutputParser()
        try:
            r = self._limpar_json(chain.invoke({"personalidade": self.PERSONALIDADE, "desejo": desejo}))
            dados = json.loads(r)
            for i, s in enumerate(dados["sugestoes"]):
                s["imagem"]  = gerar_url_imagem(s["nome"], i)
                s["youtube"] = gerar_url_youtube(s["nome"])
                s["google"]  = gerar_url_google(s["nome"])
            return {"sucesso": True, "sugestoes": dados["sugestoes"], "desejo": desejo}
        except Exception as e:
            return {"sucesso": False, "erro": str(e)}

    # ── Receita completa ──────────────────────────────────────
    def gerar_receita_completa(self, nome_receita: str, desejo: str) -> dict:
        prompt = ChatPromptTemplate.from_template("""
        {personalidade}
        Receita: "{nome_receita}" (desejo: {desejo})
        Gere a receita completa no estilo caloroso e acessível em Markdown:
        ## 👩‍🍳 Apresentação
        ## 📋 Informações (tempo preparo, cozimento, porções, dificuldade)
        ## 🛒 Ingredientes (quantidades precisas por categoria)
        ## 👨‍🍳 Modo de Preparo (numerado e detalhado)
        ## 💡 Dicas da Chef Tino (3-4 dicas)
        ## 🍷 Harmonização
        ## ♻️ Dica de Aproveitamento
        """)
        chain = prompt | self.llm | StrOutputParser()
        try:
            resultado = chain.invoke({"personalidade": self.PERSONALIDADE,
                                      "nome_receita": nome_receita, "desejo": desejo})
            # Registrar na memória
            registrar_prato(nome_receita, desejo)
            return {
                "sucesso": True, "receita": resultado, "nome": nome_receita,
                "imagem": gerar_url_imagem(nome_receita, 99),
                "youtube": gerar_url_youtube(nome_receita),
                "google": gerar_url_google(nome_receita),
            }
        except Exception as e:
            return {"sucesso": False, "erro": str(e)}

    # ── Análise nutricional da dieta ──────────────────────────
    def analisar_dieta(self) -> dict:
        """
        Analisa os pratos do histórico e gera relatório de equilíbrio nutricional.
        Retorna análise + receita balanceada se necessário.
        """
        memoria = carregar_memoria()
        historico = memoria["historico"]

        if len(historico) < 2:
            return {
                "sucesso": True,
                "suficiente": False,
                "mensagem": "Selecione pelo menos 2 receitas para gerar a análise da sua dieta."
            }

        # Montar resumo do histórico para o prompt
        ultimos = historico[-10:]  # últimas 10 seleções
        resumo_pratos = "\n".join([f"- {h['data']}: {h['nome']} (grupo: {h['grupo']})" for h in ultimos])
        grupos = memoria["grupos_alimentares"]
        total = sum(grupos.values()) or 1
        resumo_grupos = "\n".join([f"- {k.replace('_',' ').title()}: {v} vezes ({round(v/total*100)}%)"
                                   for k, v in grupos.items() if v > 0])

        prompt = ChatPromptTemplate.from_template("""
        Você é uma nutricionista brasileira especialista em alimentação saudável e
        culinária brasileira. Analise o histórico de refeições abaixo e gere um
        relatório nutricional detalhado.

        HISTÓRICO DE REFEIÇÕES (últimas seleções):
        {resumo_pratos}

        DISTRIBUIÇÃO POR GRUPO ALIMENTAR:
        {resumo_grupos}

        Responda APENAS em JSON válido sem markdown:
        {{
          "nota_geral": 7.5,
          "status": "Moderadamente balanceada",
          "emoji_status": "🟡",
          "pontos_positivos": ["ponto1", "ponto2"],
          "pontos_atencao": ["ponto1", "ponto2"],
          "grupos_em_excesso": ["grupo1"],
          "grupos_em_falta": ["grupo1", "grupo2"],
          "analise_detalhada": "Parágrafo explicando a análise em tom amigável e caloroso",
          "dieta_balanceada": true,
          "receita_balanceadora": {{
            "necessaria": true,
            "justificativa": "Por que essa receita foi escolhida para equilibrar",
            "nome": "Nome da receita equilibrante",
            "descricao": "Descrição sedutora de 2 linhas",
            "tempo": "30 min",
            "dificuldade": "Fácil",
            "emoji": "🥗",
            "ingredientes_chave": ["ingrediente1", "ingrediente2", "ingrediente3"]
          }}
        }}
        """)

        chain = prompt | self.llm_analitico | StrOutputParser()
        try:
            r = self._limpar_json(chain.invoke({
                "resumo_pratos": resumo_pratos,
                "resumo_grupos": resumo_grupos
            }))
            analise = json.loads(r)

            # Enriquecer receita balanceadora com links se necessária
            if analise.get("receita_balanceadora", {}).get("necessaria"):
                rb = analise["receita_balanceadora"]
                rb["imagem"]  = gerar_url_imagem(rb["nome"], 77)
                rb["youtube"] = gerar_url_youtube(rb["nome"])
                rb["google"]  = gerar_url_google(rb["nome"])

            return {
                "sucesso": True,
                "suficiente": True,
                "analise": analise,
                "total_refeicoes": len(historico),
                "grupos": grupos
            }
        except Exception as e:
            return {"sucesso": False, "erro": str(e)}

    # ── Recomendações baseadas no histórico ───────────────────
    def gerar_recomendacoes(self) -> dict:
        """
        Analisa as receitas mais escolhidas e gera variantes inovadoras
        para renovar o cardápio.
        """
        memoria = carregar_memoria()
        contagem = memoria["contagem"]
        historico = memoria["historico"]

        if len(historico) < 3:
            return {
                "sucesso": True,
                "suficiente": False,
                "mensagem": "Selecione pelo menos 3 receitas para receber recomendações personalizadas."
            }

        # Top 5 mais escolhidas
        top_pratos = sorted(contagem.items(), key=lambda x: x[1], reverse=True)[:5]
        top_str = "\n".join([f"- '{p}' escolhida {c} vez(es)" for p, c in top_pratos])

        # Grupos mais consumidos
        grupos = memoria["grupos_alimentares"]
        grupos_top = sorted(grupos.items(), key=lambda x: x[1], reverse=True)[:3]
        grupos_str = ", ".join([g[0].replace("_", " ") for g in grupos_top if g[1] > 0])

        prompt = ChatPromptTemplate.from_template("""
        {personalidade}

        Você analisou as preferências culinárias do usuário. Baseando-se nas receitas
        mais escolhidas e nos grupos alimentares favoritos, crie recomendações
        inovadoras que ampliem o repertório sem fugir do gosto do usuário.

        RECEITAS MAIS ESCOLHIDAS:
        {top_pratos}

        GRUPOS ALIMENTARES FAVORITOS: {grupos_favoritos}

        Gere EXATAMENTE 4 recomendações inovadoras que sejam:
        1. Variações criativas das receitas favoritas (mesmo ingrediente, técnica diferente)
        2. Novas combinações inspiradas nas preferências detectadas
        3. Pelo menos 1 opção mais saudável/leve do estilo favorito
        4. Pelo menos 1 opção com ingrediente inusitado mas acessível

        Responda APENAS JSON válido sem markdown:
        {{
          "insight": "Uma frase curta e animada explicando o que você aprendeu sobre o gosto do usuário",
          "recomendacoes": [
            {{
              "id": 1,
              "nome": "Nome Criativo e Inovador",
              "descricao": "Por que é uma evolução natural das receitas favoritas — 2 linhas",
              "tempo": "40 min",
              "dificuldade": "Fácil",
              "emoji": "🍽️",
              "por_que_voce_vai_amar": "Conexão com as preferências detectadas — 1 linha",
              "novidade": "O que é diferente e inovador nessa receita — 1 linha"
            }},
            {{"id":2,"nome":"Nome","descricao":"desc","tempo":"1h","dificuldade":"Médio","emoji":"✨","por_que_voce_vai_amar":"...","novidade":"..."}},
            {{"id":3,"nome":"Nome","descricao":"desc","tempo":"25 min","dificuldade":"Fácil","emoji":"🌿","por_que_voce_vai_amar":"...","novidade":"..."}},
            {{"id":4,"nome":"Nome","descricao":"desc","tempo":"1h30","dificuldade":"Avançado","emoji":"⭐","por_que_voce_vai_amar":"...","novidade":"..."}}
          ]
        }}
        """)

        chain = prompt | self.llm | StrOutputParser()
        try:
            r = self._limpar_json(chain.invoke({
                "personalidade": self.PERSONALIDADE,
                "top_pratos": top_str,
                "grupos_favoritos": grupos_str
            }))
            dados = json.loads(r)

            for i, rec in enumerate(dados["recomendacoes"]):
                rec["imagem"]  = gerar_url_imagem(rec["nome"], i + 50)
                rec["youtube"] = gerar_url_youtube(rec["nome"])
                rec["google"]  = gerar_url_google(rec["nome"])

            return {
                "sucesso": True,
                "suficiente": True,
                "insight": dados["insight"],
                "recomendacoes": dados["recomendacoes"],
                "top_pratos": top_pratos,
                "total_refeicoes": len(historico)
            }
        except Exception as e:
            return {"sucesso": False, "erro": str(e)}

    # ── Resumo rápido da memória ──────────────────────────────
    def resumo_memoria(self) -> dict:
        memoria = carregar_memoria()
        historico = memoria["historico"]
        contagem = memoria["contagem"]
        grupos = memoria["grupos_alimentares"]
        top = sorted(contagem.items(), key=lambda x: x[1], reverse=True)[:3]
        return {
            "total": len(historico),
            "top_3": [{"nome": n, "vezes": c} for n, c in top],
            "grupos": grupos,
            "ultimo": historico[-1] if historico else None
        }


chef_tino = AgenteChefTino()


# ============================================================================
# ROTAS FLASK
# ============================================================================

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/sugerir', methods=['POST'])
def sugerir():
    data = request.get_json()
    desejo = data.get('desejo', '').strip()
    if not desejo:
        return jsonify({"sucesso": False, "erro": "Diga o que quer comer!"}), 400
    return jsonify(chef_tino.sugerir_receitas(desejo))

@app.route('/receita', methods=['POST'])
def receita():
    data = request.get_json()
    nome   = data.get('nome', '').strip()
    desejo = data.get('desejo', '').strip()
    if not nome:
        return jsonify({"sucesso": False, "erro": "Escolha uma receita!"}), 400
    return jsonify(chef_tino.gerar_receita_completa(nome, desejo))

@app.route('/analisar-dieta', methods=['GET'])
def analisar_dieta():
    return jsonify(chef_tino.analisar_dieta())

@app.route('/recomendacoes', methods=['GET'])
def recomendacoes():
    return jsonify(chef_tino.gerar_recomendacoes())

@app.route('/memoria', methods=['GET'])
def memoria():
    return jsonify(chef_tino.resumo_memoria())

@app.route('/limpar-memoria', methods=['POST'])
def limpar_memoria():
    if os.path.exists(MEMORIA_PATH):
        os.remove(MEMORIA_PATH)
    return jsonify({"sucesso": True, "mensagem": "Memória limpa com sucesso!"})

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5001)
