# 🍳 Chef Tino — Agente de IA Culinário

Agente culinário com IA Generativa, memória persistente, análise de dieta balanceada e recomendações personalizadas baseadas no seu histórico de escolhas.

## ✨ Funcionalidades

- **🍽️ Receitas** — Digite o que quer comer e receba 4 sugestões criativas com imagens e links do YouTube
- **🥗 Dieta** — Análise nutricional automática com receita compensatória se a dieta estiver desequilibrada
- **✨ Recomendações** — IA aprende com suas escolhas e gera variantes inovadoras do seu gosto
- **📋 Histórico** — Memória persistente de todas as receitas selecionadas

## 🛠️ Tecnologias

- Python 3.13 · Flask · LangChain · Google Gemini 2.5 Flash
- HTML5 · CSS3 · JavaScript Vanilla
- Unsplash (imagens) · YouTube Search · Google Images

## ⚡ Início Rápido

```bash
# 1. Criar e ativar ambiente virtual
python3 -m venv venv
source venv/bin/activate        # macOS/Linux
venv\Scripts\activate           # Windows

# 2. Instalar dependências
pip install -r requirements.txt

# 3. Configurar chave da API (obter em aistudio.google.com)
echo "GOOGLE_API_KEY=sua-chave" > .env

# 4. Rodar
python3 app.py

# 5. Acessar
# http://localhost:5001
```

## 🗂️ Estrutura

```
chef-tino/
├── app.py                  # Backend Flask + Agente de IA
├── requirements.txt        # Dependências Python
├── .env                    # Chave da API (não versionar)
├── .gitignore
├── memoria_chef.json       # Gerado automaticamente
└── templates/
    └── index.html          # Interface web completa
```

## 🔑 API

Usa a API gratuita do Google Gemini. Obtenha sua chave em [aistudio.google.com](https://aistudio.google.com).

## 📄 Licença

MIT License — use, modifique e distribua livremente.
