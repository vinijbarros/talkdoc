# TalkDoc

MVP para envio de PDF e conversa com seu conteudo usando RAG.

## Stack

- Backend: Python 3.12, FastAPI, PyMuPDF, NumPy e Pytest.
- Frontend: React, TypeScript, Vite e Vitest.
- IA: Google Gemini, com modelos configuraveis por variaveis de ambiente.
- Execucao: Docker Compose.

## Como executar

1. Copie `.env.example` para `.env` e preencha `GOOGLE_API_KEY`.
2. Suba a aplicacao:

```bash
./run.sh up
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

## Limitacao do MVP

O backend mantem documentos, chunks e indice vetorial em memoria. Por isso, esta versao deve rodar com um unico worker/processo. Multiplos workers exigem persistencia compartilhada para documentos, status e embeddings.

## Proximas decisoes de implementacao

- Persistencia compartilhada para documentos, chunks e embeddings.
- Reprocessamento ou exclusao manual de documentos com falha.
- Politica de limites adicional: numero de paginas, quantidade de chunks e retencao de status em memoria.
- Autenticacao e isolamento de documentos por usuario.
- Retry/backoff para falhas temporarias do provedor de IA.
- Observabilidade mais completa sem registrar conteudo de PDFs, perguntas ou chaves.
