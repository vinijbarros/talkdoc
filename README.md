# TalkDoc

TalkDoc e um MVP para enviar um PDF e conversar com seu conteudo usando RAG. O projeto foi estruturado para um desafio tecnico com foco em clareza, execução simples via Docker Compose e testes independentes de APIs externas.

## 1. Visao geral

O usuário envia um PDF, o backend extrai o texto página por página, divide o conteudo em chunks, gera embeddings com Google Gemini, indexa os vetores em memória com NumPy e permite perguntas sobre o documento. A resposta e gerada pelo Gemini com um prompt que instrui o modelo a usar somente os trechos recuperados.

O MVP usa armazenamento em memória para documentos, chunks e indice vetorial. Portanto, ele deve rodar com um unico worker/processo.

## 2. Funcionalidades

- Upload de PDF por clique ou drag-and-drop.
- Validação de extensão, content-type, tamanho máximo e arquivo vazio.
- Extração de texto com PyMuPDF.
- Rejeição de PDFs inválidos ou sem texto extraível.
- Processamento em background com estados `pending`, `processing`, `ready` e `failed`.
- Chunking com overlap e preservação de página/chunk/posição.
- Embeddings Gemini configuráveis por ambiente.
- Indice vetorial em memoria com NumPy e similaridade de cosseno.
- Chat RAG com histórico local limitado.
- Referências por resposta com página, trecho, chunk e score.
- Frontend responsivo com estados de loading, erro e retry.
- Testes backend com Pytest e frontend com Vitest.

## 3. Arquitetura e fluxo do RAG

Backend:

- `app/api`: rotas HTTP, injeção de dependências e respostas da API.
- `app/core`: configuração por ambiente e logging.
- `app/schemas`: contratos Pydantic de documentos, perguntas, respostas, fontes e erros.
- `app/services`: validação de upload, extração de PDF, chunking, embeddings, indice vetorial, retrieval, prompt e geração.
- `tests`: testes unitários e de integração.

Frontend:

- `components`: upload e chat.
- `pages`: composição da tela principal.
- `services`: cliente HTTP centralizado.
- `types`: tipos TypeScript alinhados aos schemas do backend.
- `hooks`: hooks auxiliares.

Fluxo:

1. `POST /api/documents` recebe o PDF.
2. O backend valida metadados e conteudo inicial do arquivo.
3. O documento e registrado em memória como `pending`.
4. O PDF e salvo apenas como arquivo temporário.
5. Uma tarefa em background muda o status para `processing`.
6. O texto e extraido por página com PyMuPDF.
7. O texto e dividido em chunks com página e posição.
8. O Gemini gera embeddings em lote.
9. Os vetores sao normalizados e indexados em memória com NumPy.
10. O status muda para `ready` ou `failed`.
11. O frontend faz polling em `GET /api/documents/{document_id}/status`.
12. Com o documento pronto, o chat envia perguntas para `POST /api/documents/{document_id}/questions`.
13. O backend recupera os chunks top-k, monta o prompt e chama o modelo de geracao.
14. A resposta retorna `answer` e `sources`.

## 4. Stack utilizada

- Python 3.12
- FastAPI
- Pydantic Settings
- PyMuPDF
- NumPy
- Google Gen AI SDK
- Pytest
- React
- TypeScript
- Vite
- Vitest
- Docker Compose

## 5. Instrucoes de execucao local

Backend sem Docker:

```bash
cd backend
python3.12 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
uvicorn app.main:app --reload
```

Frontend sem Docker:

```bash
cd frontend
npm install
npm run dev
```

URLs padrao:

- Backend: `http://localhost:8000`
- Frontend: `http://localhost:5173`
- Docs FastAPI: `http://localhost:8000/docs`

## 6. Instrucoes com Docker

Crie o arquivo `.env` a partir do exemplo:

```bash
cp .env.example .env
```

Preencha `GOOGLE_API_KEY` no `.env`.

Suba o projeto:

```bash
docker compose up --build
```

Ou use o script auxiliar:

```bash
./run.sh up
```

O `run.sh up` verifica se já existem containers do projeto rodando, derruba com `docker compose down` e sobe novamente.

Comandos úteis:

```bash
./run.sh start
./run.sh stop
./run.sh restart
./run.sh logs
./run.sh ps
./run.sh validate
```

Build de frontend em modo produção:

```bash
./run.sh prod-frontend
```

## 7. Variaveis de ambiente

Arquivo base: `.env.example`.

| Variavel | Uso | Exemplo |
|---|---|---|
| `APP_NAME` | Nome da API | `TalkDoc API` |
| `APP_VERSION` | Versao exibida no FastAPI | `0.1.0` |
| `API_PREFIX` | Prefixo das rotas | `/api` |
| `LOG_LEVEL` | Nivel de log | `INFO` |
| `BACKEND_HOST` | Host do backend | `0.0.0.0` |
| `BACKEND_PORT` | Porta do backend | `8000` |
| `CORS_ORIGINS` | Origens liberadas, separadas por virgula | `http://localhost:5173` |
| `MAX_UPLOAD_SIZE_BYTES` | Limite de upload do PDF | `10485760` |
| `GOOGLE_API_KEY` | Chave do Google Gemini | vazio no exemplo |
| `GEMINI_CHAT_MODEL` | Modelo de geracao | `gemini-2.5-flash-lite` |
| `GEMINI_EMBEDDING_MODEL` | Modelo de embeddings | `gemini-embedding-2` |
| `EMBEDDING_DIMENSIONS` | Dimensao solicitada para embeddings | `768` |
| `DEFAULT_RETRIEVAL_TOP_K` | Quantidade de chunks recuperados | `5` |
| `SOURCE_EXCERPT_MAX_CHARS` | Tamanho maximo dos trechos nas fontes | `300` |
| `MAX_QUESTION_CHARS` | Tamanho maximo da pergunta | `2000` |
| `VITE_API_BASE_URL` | URL da API usada pelo frontend | `http://localhost:8000` |


## 8. Endpoints da API

Health check:

```http
GET /api/health
```

Upload de documento:

```http
POST /api/documents
Content-Type: multipart/form-data
```

Resposta:

```json
{
  "document_id": "uuid",
  "status": "pending",
  "message": "Documento recebido. Processamento iniciado em background."
}
```

Status do documento:

```http
GET /api/documents/{document_id}/status
```

Pergunta:

```http
POST /api/documents/{document_id}/questions
Content-Type: application/json
```

Body:

```json
{
  "question": "Qual e o prazo citado no documento?",
  "history": [
    { "role": "user", "content": "Resumo do documento?" },
    { "role": "assistant", "content": "Resumo..." }
  ]
}
```

Resposta:

```json
{
  "document_id": "uuid",
  "answer": "Resposta baseada no contexto recuperado.",
  "sources": [
    {
      "page": 2,
      "excerpt": "Trecho recuperado...",
      "chunk_id": "uuid",
      "score": 0.87
    }
  ]
}
```

Codigos relevantes:

- `202`: upload aceito e processamento iniciado.
- `400`: arquivo inválido.
- `404`: documento inexistente.
- `409`: pergunta enviada antes de o documento ficar pronto.
- `422`: payload inválido ou pergunta grande demais.
- `503`: provedor de IA indisponível.

## 9. Estrategia de chunking, embeddings e top-k

Chunking:

- O texto e normalizado por página.
- Cada chunk tem aproximadamente 900 caracteres.
- O overlap padrão e de 180 caracteres.
- O algoritmo tenta cortar em espacos para evitar quebrar palavras.
- Cada chunk preserva `document_id`, `chunk_id`, `page_number`, `text` e `position`.

Embeddings:

- O backend usa o SDK atual `google-genai`.
- O modelo e configurado por `GEMINI_EMBEDDING_MODEL`.
- A dimensão e configurada por `EMBEDDING_DIMENSIONS`.
- Os vetores são validados e normalizados antes de entrar no indice.

Retrieval:

- O indice vetorial fica em memoria.
- A similaridade e calculada por produto escalar entre vetores normalizados, equivalente a cosseno.
- O `top-k` padrão e configurado por `DEFAULT_RETRIEVAL_TOP_K`, com valor inicial `5`.

## 10. Testes

Backend:

```bash
docker compose run --rm backend pytest
```

Frontend:

```bash
docker compose run --rm frontend npm run lint
docker compose run --rm frontend npm run build
docker compose run --rm frontend npm test
```

Tudo junto:

```bash
./run.sh validate
```

Os testes usam provedores fake/deterministicos para embeddings e geração, evitando dependencia de internet ou chave real.

## 11. Decisões técnicas e trade-offs

- O armazenamento em memória reduz complexidade e atende ao escopo de MVP, mas não sobrevive a restart.
- Nao foi adicionado vector database porque o desafio pede execucão simples e poucos documentos.
- O processamento usa background task do FastAPI, suficiente para MVP de um worker.
- O PDF não é armazenado permanentemente; apenas um arquivo temporário e criado e removido.
- Logs evitam conteudo de PDF, perguntas, stack trace para usuario e chaves.
- O frontend usa estado local para histórico, enviando apenas mensagens recentes para limitar payload.
- O Docker Compose e voltado a desenvolvimento simples; o Dockerfile do frontend tambem inclui stage de producao com Nginx.

## 12. Limitações conhecidas

- Documentos, chunks e indice somem ao reiniciar o backend.
- O backend deve rodar com um único worker.
- Não há autenticação nem isolamento por usuário.
- Não há persistência de histórico de chat.
- PDFs escaneados sem OCR serão rejeitados se não tiverem texto extraível.
- Falhas temporarias do provedor de IA retornam mensagem segura, mas ainda não há retry/backoff automatico.
- Não há limite por número de páginas ou quantidade máxima de chunks.


## 13. Uso de ferramentas de IA durante o desenvolvimento

Ferramentas de IA foram usadas como apoio para acelerar scaffolding, revisão técnica, escrita de testes, ajustes de Docker e documentação.

As decisões finais de arquitetura, escopo do MVP, trade-offs, validações de seguranca, comandos executados e revisão do resultado permanecem sob responsabilidade do autor. 
