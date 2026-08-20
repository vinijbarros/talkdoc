# TalkDoc

MVP para envio de PDF e conversa com seu conteudo usando RAG.

## Stack

- Backend: Python 3.12, FastAPI, PyMuPDF, NumPy e Pytest.
- Frontend: React, TypeScript, Vite e Vitest.
- IA: Google Gemini, com modelos configuraveis por variaveis de ambiente.
- Execucao: Docker Compose.

## Como executar

1. Copie `.env.example` para `.env` e preencha `GOOGLE_API_KEY` quando a integracao real com Gemini for implementada.
2. Suba a aplicacao:

```bash
docker compose up --build
```

Backend: `http://localhost:8000`

Frontend: `http://localhost:5173`

## Execucao local

Backend:

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
uvicorn app.main:app --reload
pytest
```

Frontend:

```bash
cd frontend
npm install
npm run dev
npm test
```

## Arquitetura inicial

O backend usa organizacao em camadas:

- `api`: rotas HTTP.
- `core`: configuracao da aplicacao.
- `schemas`: contratos de entrada e saida.
- `services`: regras de aplicacao e integracoes.
- `tests`: testes automatizados.

O frontend esta separado por responsabilidade:

- `components`: componentes reutilizaveis.
- `pages`: telas da aplicacao.
- `services`: clientes HTTP e integracoes.
- `types`: tipos compartilhados.
- `hooks`: hooks de estado e comportamento.

## Proximas decisoes de implementacao

- Estrategia de chunking do texto extraido dos PDFs.
- Persistencia temporaria ou permanente de documentos, chunks e embeddings.
- Implementacao de embeddings com Gemini ou fallback local.
- Montagem do indice vetorial com NumPy e similaridade de cosseno.
- Pipeline completo de RAG: recuperacao, prompt e geracao de resposta.
- Politica de limites: tamanho maximo de PDF, numero de paginas e retencao de arquivos.
- Autenticacao e isolamento de documentos por usuario.
