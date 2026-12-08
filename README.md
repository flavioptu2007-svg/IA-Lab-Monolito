# IA-Lab Unified

[![🇧🇷 Português](README.md)](README.md) [![🇺🇸 English](README.en.md)](README.en.md)
[![CI](https://github.com/flavioptu2007-svg/IA-Lab-Monolito/actions/workflows/ci.yml/badge.svg)](https://github.com/flavioptu2007-svg/IA-Lab-Monolito/actions/workflows/ci.yml)

**Monolito FastAPI** que unifica 5 projetos em um único ecossistema de IA, áudio, RAG, educação e inferência local.

```
📦 ia-lab-unified v2.1.1
├── 🧠 8 providers de IA (OpenAI, Claude, Gemini, Groq, GLM, Perplexity, Ollama, BitNet)
├── 🎙️ Pipeline de áudio completo (STT, TTS, VAD, efeitos, microfone virtual)
├── 📚 RAG com Qdrant (busca semântica + contexto aumentado)
├── 💬 Chat SSE com histórico (migrado do Coraci)
├── 🏫 Módulo educacional (planos de aula, BNCC, avaliações, calendário)
├── 🔧 OpenVINO opcional (inferência local Intel)
├── 🔢 BitNet (LLM 1-bit ultra-eficiente em CPU)
├── 🧪 Suíte de testes completa (pytest)
├── 📡 61 endpoints REST
└── 🐳 13 serviços Docker orquestrados
```

---

## 🚀 Guia Rápido de 5 Minutos

```bash
# 1. Clone e instale
pip install -e ".[dev]"

# 2. Configure as variáveis de ambiente
cp .env.example .env
# Edite .env com suas API keys (pelo menos uma)

# 3. Inicie o servidor
uvicorn api.server:app --reload --port 8000

# 4. Teste se está funcionando
curl http://localhost:8000/api/health

# 5. Abra o dashboard
cd web/dashboard && npm install && npm run dev
# Acesse http://localhost:5173
```

### Comandos essenciais

| O que fazer | Comando |
|-------------|---------|
| Rodar testes | `python3 -m pytest tests/ -v` |
| Testar chat | `curl -X POST http://localhost:8000/api/chat -H 'Content-Type: application/json' -d '{"prompt":"Olá"}'` |
| Ver providers | `curl http://localhost:8000/api/providers` |
| Ver docs da API | Abrir `http://localhost:8000/docs` |
| Instalar grupo education (inclui inferência local) | `pip install -e ".[education]"` |
| Rodar com Docker | `docker compose up -d` |

---

## Índice

- [Arquitetura](#arquitetura)
- [Instalação](#instalação)
- [Configuração](#configuração)
- [Desenvolvimento Local com IA (grátis)](#desenvolvimento-local-com-ia-grátis)
- [Execução](#execução)
- [Docker Compose](#docker-compose)
- [Auditoria do Google Drive](#auditoria-do-google-drive)
- [API Endpoints](#api-endpoints)
- [Testes](#testes)
- [Estrutura do Projeto](#estrutura-do-projeto)
- [Troubleshooting](#troubleshooting)
- [Contribuição](#contribuição)

---

## Papel no ecossistema

Direção proposta para organizar o desenvolvimento; integrações futuras devem ser
validadas antes de serem anunciadas como disponíveis.

| Repositório | Responsabilidade |
| --- | --- |
| [IA-Lab-Monolito](https://github.com/flavioptu2007-svg/IA-Lab-Monolito) | Serviços reutilizáveis de IA, provedores, áudio e RAG. |
| [portal-projetos](https://github.com/flavioptu2007-svg/portal-projetos) | Acesso às atividades e jogos educacionais; já possui cliente da API IA-Lab. |

> **Nota (07/12/2026):** os repositórios `historiaia-copilot`, `historiaia-platform` e `IA-Lab-Enterprise` existem nesta conta, mas são privados — por isso os links retornam 404 para quem não tem acesso. As linhas foram removidas até que sejam tornados públicos. (Corrige a nota de 04/12/2026, que os tratava como inexistentes.)

Novas funcionalidades pedagógicas devem priorizar o Copilot; capacidades genéricas
de IA devem priorizar o Monolito. A comunicação entre aplicações deve usar contratos
de API documentados, evitando copiar implementações entre repositórios. Isso é uma
diretriz de evolução, não uma declaração de integração já concluída.

## Arquitetura

### Ciclo de Vida da Aplicação

O FastAPI moderno usa o padrão **lifespan** (substituindo `@app.on_event` que é deprecado):

```
FastAPI(lifespan=lifespan)
    │
    ├── Startup ──────────────────────────────────────┐
    │   • init_db()         — SQLite Coraci           │
    │   • db_load_all()     — Carrega conversas       │
    │   • load_config()     — Carrega configurações   │
    │   └─ logger.info()    — Log de inicialização    │
    │                                                 │
    ├── Aplicação rodando (yield)                     │
    │   • 61 endpoints REST                           │
    │   • 8 providers de IA                           │
    │   • SSE streaming, áudio, RAG, educação         │
    │                                                 │
    └── Shutdown ─────────────────────────────────────┘
        • VectorStore.close()     — Qdrant socket
        • close_db()              — SQLite WAL checkpoint
        • AudioEngine.close()     — PipeWire/PulseAudio
        • AIService.close()       — Providers (futuro)
        └─ logger.info()          — Log de encerramento
```

### Diagrama do Sistema

```
┌─────────────────────────────────────────────────────────────────────────┐
│                        FastAPI Monolito (lifespan)                      │
│                                                                         │
│  ┌─────────────────────────────────────────────────────────────────┐    │
│  │                 register_routers(app)                            │    │
│  │  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌────────────────────┐  │    │
│  │  │ API v1   │ │ API v2   │ │ API v2   │ │ API v2             │  │    │
│  │  │ Chat/IA  │ │ Chat SSE │ │ OpenVINO │ │ Education (BNCC)   │  │    │
│  │  └────┬─────┘ └────┬─────┘ └────┬─────┘ └─────────┬──────────┘  │    │
│  └───────┼────────────┼────────────┼──────────────────┼──────────────┘    │
│          │            │            │                  │                    │
│  ┌───────▼────────────▼────────────▼──────────────────▼──────────────┐    │
│  │                     Core Services                                 │    │
│  │  AIService · TaskClassifier · AudioEngine · VectorStore · Cache    │    │
│  └────────────────────────────────┬──────────────────────────────────┘    │
│                                   │                                       │
│  ┌────────────────────────────────▼──────────────────────────────────┐    │
│  │                     Providers (8)                                 │    │
│  │  OpenAI · Claude · Gemini · Groq · GLM · Perplexity · Ollama · B. │    │
│  └───────────────────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────────────────┘

┌──────────┐ ┌──────────┐ ┌──────────────┐ ┌──────────────┐ ┌──────────┐
│  Qdrant  │ │ SQLite   │ │ PipeWire /   │ │ PostgreSQL   │ │ OpenVINO │
│  (RAG)   │ │ (Coraci) │ │ PulseAudio   │ │ (Educação)   │ │(Opcional)│
└──────────┘ └──────────┘ └──────────────┘ └──────────────┘ └──────────┘
```

### Módulos Core (`src/core/`)

| Módulo | Responsabilidade |
|--------|-----------------|
| **`src/core/lifespan.py`** | Context manager de startup/shutdown — init DB, carrega dados, fecha conexões |
| **`src/core/routers.py`** | `register_routers(app)` — centraliza todos os `include_router` |
| **`src/core/config.py`** | `UnifiedSettings` — configuração unificada de todos os módulos |

### LeituraIA opcional

O arquivo `src/core/routers.py` tenta importar o pacote irmão `leituraia`.
Esse pacote não é distribuído neste repositório. Quando o import falha, a aplicação
continua sem registrar as rotas de leitura. Uma instalação limpa não deve presumir
que essas rotas estejam disponíveis. Confira as rotas publicadas em `/docs`.

### Routers Centralizados

Todos os routers são registrados em um único lugar — `src/core/routers.py`:

```python
def register_routers(app: FastAPI) -> None:
    app.include_router(chat_v2_router)
    app.include_router(openvino_router)
    app.include_router(education_router)
    # Adicione novos routers aqui
```

### Shutdown Graceful

No encerramento da API, o lifespan libera automaticamente:

| Recurso | O que fecha |
|---------|-------------|
| **Qdrant** (`VectorStore`) | Socket gRPC/REST do cliente persistente |
| **SQLite** (`close_db()`) | Checkpoint WAL → `.db-wal`/`.db-shm` limpos |
| **AudioEngine** | Dispositivos PipeWire/PulseAudio (se inicializado) |
| **AIService** | Providers/cache de classes (preparado para futuro) |

### Projetos Unificados

| Projeto Original | Módulo no Monolito | Status |
|-----------------|-------------------|--------|
| **IA-Lab Enterprise** (raiz) | Core: API, providers, áudio, RAG | ✅ Nativo |
| **Coraci** (Flask) | `src/api/v2/chat_coraci.py` | ✅ Migrado para FastAPI SSE |
| **BitNet** (LLM 1-bit) | `ai/providers/bitnet.py` | ✅ 8º provider |
| **OpenVINO** (Intel AI Lab) | `src/openvino/` (opcional) | ✅ Módulo opcional |
| **HistóriaIA** (Educação) | `src/education/` | ✅ Módulo integrado |

---

## Instalação

### Pré-requisitos

- Python ≥ 3.11
- Redis (opcional, para cache)
- Qdrant (opcional, para RAG)

### Instalação básica (core)

```bash
pip install -e .
```

### Grupos opcionais disponíveis

Os extras declarados no `pyproject.toml` atual são `dev` e `education`:

```bash
# Core + ferramentas de desenvolvimento
pip install -e ".[dev]"

# Core + dependências de RAG e inferência usadas pelo grupo education
pip install -e ".[education]"

# Ambiente de desenvolvimento com ambos os grupos
pip install -e ".[dev,education]"
```

O grupo `education` atualmente inclui LangChain, Transformers, OpenVINO e
optimum-intel. Portanto, também instala dependências de inferência local; não
representa uma instalação isolada de PostgreSQL e autenticação.

Os extras `stt`, `tts`, `openvino`, `langchain`, `bitnet` e `all` não estão
declarados neste pacote. Instalar um extra inexistente não habilita o recurso.
Dependências e serviços adicionais de áudio e modelos devem ser verificados na
implementação correspondente antes de habilitá-los.

### Evolução da instalação

Separar as dependências de inferência local das dependências educacionais é uma
próxima etapa. A mudança deve preservar compatibilidade para quem já usa
`.[education]` e validar inicialização e testes em ambientes mínimos e completos.

---

## Configuração

Copie o arquivo de exemplo e configure as variáveis de ambiente:

```bash
cp .env.example .env
```

> 📄 O modelo está em [`.env.example`](.env.example): só as variáveis essenciais vêm ativas; as demais estão comentadas, com a descrição ao lado.

### Variáveis principais

| Variável | Padrão | Descrição |
|----------|--------|-----------|
| `IA_LAB_PRIMARY_PROVIDER` | `openai` | Provedor padrão |
| `IA_LAB_OPENAI_API_KEY` | — | API key OpenAI |
| `IA_LAB_CLAUDE_API_KEY` | — | API key Anthropic Claude |
| `IA_LAB_GEMINI_API_KEY` | — | API key Google Gemini |
| `IA_LAB_GROQ_API_KEY` | — | API key Groq |
| `IA_LAB_GLM_API_KEY` | — | API key GLM (Zhipu) |
| `IA_LAB_PERPLEXITY_API_KEY` | — | API key Perplexity |
| `IA_LAB_OLLAMA_BASE_URL` | `http://localhost:11434` | URL do Ollama |
| `IA_LAB_BITNET_BASE_URL` | `http://localhost:8080/v1` | URL do BitNet |
| `IA_LAB_QDRANT_HOST` | `localhost` | Host do Qdrant |
| `IA_LAB_LOG_LEVEL` | `INFO` | Nível de log |

> 💡 **Dica:** Você só precisa de **uma** API key para começar. Defina `IA_LAB_OPENAI_API_KEY` ou use o Ollama local (zero configuração).

---

## Desenvolvimento Local com IA (grátis)

A forma mais simples de rodar o chat com IA **sem gastar nada**: o provider **Gemini** do Google AI Studio (conta gratuita, **sem cartão de crédito**). Guia completo: **[`ENV_LOCAL_GEMINI.md`](ENV_LOCAL_GEMINI.md)**.

### Passo a passo

```bash
# 1. Configure o .env (modelo sem segredos):
cp .env.example .env
# 2. Edite .env e cole sua chave gratuita em IA_LAB_GEMINI_API_KEY
#    (obtenha em https://aistudio.google.com/apikey — sem cartão)

# 3. Sobe o servidor local (porta 8099) e testa o chat com 1 comando:
./scripts/chat_local.sh
```

### Tudo com um clique

O script [`scripts/chat_local.sh`](scripts/chat_local.sh) sobe o servidor **e já testa o `/api/chat`**, mostrando resposta + latência:

| Comando | O que faz |
|---------|-----------|
| `./scripts/chat_local.sh` | Sobe o servidor (porta 8099) + testa o chat |
| `./scripts/chat_local.sh --pergunta "..."` | Testa com pergunta customizada |
| `./scripts/chat_local.sh --status` | Mostra se está no ar + PID |
| `./scripts/chat_local.sh --parar` | Derruba o servidor |
| `./scripts/chat_local.sh --porta 9000` | Usa outra porta |

Swagger local: `http://127.0.0.1:8099/docs`

### Configuração recomendada (já no `.env.example`)

| Variável | Valor recomendado | Motivo |
|----------|------------------|--------|
| `IA_LAB_PRIMARY_PROVIDER` | `gemini` | Grátis, sem cartão |
| `IA_LAB_GEMINI_API_KEY` | `AQ...` (sua chave) | Google AI Studio |
| `IA_LAB_GEMINI_MODEL` | `gemini-3.1-flash-lite` | ~1,5s, respostas completas |
| `IA_LAB_RAG_ENABLED` | `false` | RAG exige Qdrant local |

> ⚠️ **Segurança:** o `.env` está no `.gitignore` — a chave **nunca** deve ser commitada. Em produção ela vive apenas nas env vars do Render/dashboard. Veja detalhes em [`ENV_LOCAL_GEMINI.md`](ENV_LOCAL_GEMINI.md).

---

## Execução

### Servidor API

```bash
# Desenvolvimento (com reload)
uvicorn api.server:app --reload --port 8000
```

A API estará disponível em `http://localhost:8000`.

- Documentação interativa: `http://localhost:8000/docs`
- Documentação ReDoc: `http://localhost:8000/redoc`

### Dashboard Web

```bash
cd web/dashboard
npm install
npm run dev
# Acesse http://localhost:5173
```

O Vite faz proxy de `/api/*` para `localhost:8000` automaticamente.

Opcional: para ativar a identificação de dispositivo (agente Fingerprint),
copie `web/dashboard/.env.example` para `web/dashboard/.env.local` e preencha
`VITE_FINGERPRINT_PUBLIC_API_KEY`. Sem a variável o agente não é inicializado e
o dashboard funciona normalmente.

### Demonstração de áudio

```bash
./scripts/audio/demo_audio.sh           # Dry-run: mostra o que seria feito
./scripts/audio/demo_audio.sh --apply   # Demonstração completa
./scripts/audio/demo_audio.sh --quick   # Apenas diagnóstico + backup
```

---

## Docker Compose

O ecossistema completo pode ser executado via Docker Compose com profiles seletivos:

### Apenas core (sempre ativo)

```bash
docker compose up -d
# Sobe: api, coraci, redis, qdrant
```

### Core + BitNet (LLM 1-bit)

```bash
docker compose --profile llm up -d
```

### Core + OpenVINO

```bash
docker compose --profile openvino up -d
```

### Core + HistóriaIA

```bash
docker compose --profile historiaia up -d
```

### Tudo

```bash
docker compose --profile all up -d
```

### Serviços

| Serviço | Porta | Profile | Descrição |
|---------|:-----:|:-------:|-----------|
| **api** | `8000` | sempre | Monolito FastAPI |
| **coraci** | `5000` | sempre | Chat Flask (legado) |
| **redis** | `6379` | sempre | Cache + sessões |
| **qdrant** | `6333` | sempre | Vector database (RAG) |
| **bitnet** | `8080` | `llm, all` | LLM 1-bit |
| **openvino-dashboard** | `8501` | `openvino, all` | Streamlit dashboard |
| **openvino-flask** | `5001` | `openvino, all` | Flask dashboard |
| **vad** | — | `audio, all` | Escuta contínua |
| **batch** | — | `batch, all` | Processamento em lote |
| **docs** | `8002` | `dev, all` | MkDocs |
| **historiaia-db** | `5432` | `historiaia, all` | PostgreSQL |
| **historiaia-app** | `8001` | `historiaia, all` | FastAPI HistóriaIA |
| **test** | — | `test` | Suite de testes |

---

## Auditoria do Google Drive

Ferramenta para inventariar, deduplicar e renomear o Google Drive (via `rclone`,
remote `gdrive:`). **Não altera nada no Drive** até aprovação explícita: o
`apply` é dry-run por padrão.

```bash
# 1) Inventário completo → ~/drive-audit/inventory.{jsonl,csv}
python3 -m src.drive_audit inventory

# 2) Pastas vazias, duplicatas por hash, plano de renomeação e summary.md
python3 -m src.drive_audit analyze

# 3) Revisar ~/drive-audit/{summary.md,duplicates.csv,rename_plan.csv} e então:
python3 -m src.drive_audit apply            # simulação (dry-run)
python3 -m src.drive_audit apply --confirm  # envia as duplicatas à lixeira
python3 -m src.drive_audit apply --lote ~/drive-audit/lote1_backups.csv --confirm
```

O `apply --lote <csv>` aplica **só o lote aprovado** (CSV no mesmo formato de
`duplicates.csv`, com as colunas extras `keep_path`/`keep_size_bytes` sendo
ignoradas). Sem `--lote`, usa o `duplicates.csv` inteiro — por isso, na prática,
revisar e aprovar por lote.

O `inventory` é **resumível**: lista a raiz uma vez e depois as pastas de topo
em lotes (`--max-dirs`, padrão 120). Se a fila não esvaziar, rode o comando de
novo e ele continua de onde parou (`inventory.state.json`). Para árvores
grandes, rode em background: `bash ~/drive-audit/crawl.sh`.

Os artefatos ficam em `~/drive-audit/` (ignorado pelo git); o código em
`src/drive_audit/` (coberto por ruff, mypy e pytest). O andamento da
organização — lotes aprovados, pastas vazias e arquivos da raiz — é registrado
em `~/drive-audit/estado-*.md`.

---

## API Endpoints

### v1 — Chat, Áudio e Sistema

| Método | Endpoint | Descrição |
|--------|----------|-----------|
| `GET` | `/api/health` | Health check (Qdrant, Ollama) |
| `GET` | `/api/health/live` | Health check (liveness — só verifica se o processo responde) |
| `GET` | `/api/health/ready` | Health check (readiness — verifica as dependências externas) |
| `GET` | `/api/providers` | Listar providers configurados |
| `GET` | `/api/agents` | Listar agentes especializados |
| `POST` | `/api/chat` | Chat com IA (roteamento inteligente) |
| `GET` | `/api/history` | Histórico de conversas |
| `DELETE` | `/api/history` | Limpar histórico |
| `GET` | `/api/metrics` | Métricas Prometheus |
| `GET` | `/api/config` | Configuração do sistema |
| `GET` | `/api/audio/status` | Status do módulo de áudio |
| `GET` | `/api/audio/devices` | Dispositivos de áudio |
| `POST` | `/api/audio/record` | Gravar áudio |
| `POST` | `/api/audio/stt` | Speech-to-text |
| `POST` | `/api/audio/tts` | Text-to-speech |
| `POST` | `/api/audio/effects` | Processar áudio |
| `POST` | `/api/audio/mic/create` | Criar microfone virtual |
| `POST` | `/api/audio/mic/remove` | Remover microfone virtual |
| `GET` | `/api/audio/mic/status` | Status do microfone virtual |
| `GET` | `/api/audio/metrics` | Métricas Prometheus de áudio |
| `GET` | `/api/audio/config` | Configuração do módulo de áudio |

### v2 — Chat SSE (Coraci)

| Método | Endpoint | Descrição |
|--------|----------|-----------|
| `POST` | `/api/v2/chat` | Chat SSE streaming |
| `GET` | `/api/v2/conversations` | Listar conversas |
| `GET` | `/api/v2/conversations/{id}` | Obter conversa |
| `DELETE` | `/api/v2/conversations/{id}` | Apagar conversa |
| `DELETE` | `/api/v2/conversations` | Limpar todas |
| `GET` | `/api/v2/config` | Obter configuração |
| `POST` | `/api/v2/config` | Atualizar configuração |
| `POST` | `/api/v2/config/test` | Testar conexão |

### v2 — OpenVINO (opcional)

| Método | Endpoint | Descrição |
|--------|----------|-----------|
| `GET` | `/api/v2/openvino/health` | Health check |
| `POST` | `/api/v2/openvino/generate` | Geração de texto |
| `POST` | `/api/v2/openvino/transcribe` | Transcrição Whisper |
| `POST` | `/api/v2/openvino/rag/query` | Pergunta RAG |
| `GET` | `/api/v2/openvino/models` | Listar modelos |

> **Nota:** Todos os endpoints OpenVINO retornam `503` com `detail="openvino_not_available"` quando o OpenVINO não está instalado.

### v2 — Education (HistóriaIA)

| Método | Endpoint | Descrição |
|--------|----------|-----------|
| `GET` | `/api/v2/education/health` | Health check |
| `GET` | `/api/v2/education/bncc/skills` | Listar habilidades BNCC |
| `GET` | `/api/v2/education/bncc/competences` | Listar competências |
| `POST` | `/api/v2/education/lesson-plans` | Criar plano de aula |
| `GET` | `/api/v2/education/lesson-plans` | Listar planos de aula |
| `GET` | `/api/v2/education/lesson-plans/{id}` | Obter plano de aula |
| `PATCH` | `/api/v2/education/lesson-plans/{id}` | Atualizar plano de aula |
| `DELETE` | `/api/v2/education/lesson-plans/{id}` | Remover plano de aula |
| `POST` | `/api/v2/education/activities` | Criar atividade |
| `GET` | `/api/v2/education/activities` | Listar atividades |
| `GET` | `/api/v2/education/activities/{id}` | Obter atividade |
| `PATCH` | `/api/v2/education/activities/{id}` | Atualizar atividade |
| `DELETE` | `/api/v2/education/activities/{id}` | Remover atividade |
| `POST` | `/api/v2/education/evaluations` | Criar avaliação |
| `GET` | `/api/v2/education/evaluations` | Listar avaliações |
| `GET` | `/api/v2/education/evaluations/{id}` | Obter avaliação |
| `PATCH` | `/api/v2/education/evaluations/{id}` | Atualizar avaliação |
| `DELETE` | `/api/v2/education/evaluations/{id}` | Remover avaliação |
| `POST` | `/api/v2/education/calendar` | Criar evento |
| `GET` | `/api/v2/education/calendar` | Listar eventos |
| `DELETE` | `/api/v2/education/calendar/{id}` | Remover evento |

### v2 — Education — Geração de materiais

| Método | Endpoint | Descrição |
|--------|----------|-----------|
| `POST` | `/api/v2/education/generate` | Gerar material educacional |
| `GET` | `/api/v2/education/materials` | Listar materiais gerados |
| `POST` | `/api/v2/education/materials/{kind}/{material_id}/review` | Revisar material |
| `GET` | `/api/v2/education/tools` | Listar ferramentas de geração |
| `GET` | `/api/v2/education/materials/presentation/{material_id}/checks` | Verificações de qualidade da apresentação |
| `GET` | `/api/v2/education/materials/presentation/{material_id}/export/{file_format}` | Exportar apresentação (html ou pptx) |

---

## Testes

```bash
# Executar todos os testes
python3 -m pytest tests/ -v

# Testes específicos
python3 -m pytest tests/test_openvino_module.py -v
python3 -m pytest tests/test_education_module.py -v
python3 -m pytest tests/test_bitnet_provider.py -v
python3 -m pytest tests/test_api_v2_chat.py -v
python3 -m pytest tests/test_e2e_monolito.py -v  # Testes E2E das principais rotas

# Com cobertura
python3 -m pytest tests/ --cov=ai,api,src --cov-report=term-missing

# Testes via Docker
docker compose --profile test up
```

### Suíte atual: confira a contagem com `pytest tests/ --collect-only`

> **Nota (04/12/2026):** a coleta mediu 857 testes neste ambiente (dependências principais instaladas); a contagem varia com as dependências opcionais instaladas, por isso o número exato não é fixado aqui. Os valores anteriores (802 e 818) estavam desatualizados.

O repositório tem mais de um projeto; a matriz que roda tudo num comando só é
[`scripts/test_all.sh`](scripts/test_all.sh):

```bash
./scripts/test_all.sh                  # monolito + dashboard + leituraia + web/api + odysseus
./scripts/test_all.sh --fast           # sem builds npm e sem odysseus
./scripts/test_all.sh --only monolito  # pytest, ruff, mypy, shellcheck e bats
```

As suítes também rodam juntas num único processo (monolito, LeituraIA e painel):

```bash
python3 -m pytest tests/ Projetos/leituraia Projetos/web/api/tests
```

Áreas cobertas no monolito: core (IA, providers, settings), chat SSE do Coraci,
BitNet, OpenVINO, educação, E2E do monolito, áudio, segurança (API key/SSRF),
`src/historia_gen` e `src/drive_audit`.

> 🔧 Se a verificação `odysseus` falhar com `Failed to create stream fd`, é o
> hook `im-config` do `/etc/profile` do host, não o projeto: a matriz explica o
> caso e o diagnóstico completo está em
> [`docs/troubleshooting/odysseus-sandbox-im-config.md`](docs/troubleshooting/odysseus-sandbox-im-config.md).

> 💡 **Nota:** se o plugin `pytest-flask` estiver instalado no ambiente, ele conflita com as fixtures do FastAPI e gera erros (`AttributeError: response_class`). Remova com `pip uninstall pytest-flask`.

---

## Estrutura do Projeto

```
/home/flavio/                     # raiz do repositório (monolito + ferramentas)
├── api/
│   └── server.py                 # FastAPI app (lifespan + register_routers)
├── ai/                           # Núcleo de IA
│   ├── providers/                # OpenAI, Claude, Gemini, Groq, GLM, Perplexity, Ollama, BitNet
│   ├── service.py                # AIService — orquestrador de providers
│   ├── settings.py               # Settings (SecretStr, ProviderName Literal)
│   ├── classifier.py             # TaskClassifier
│   ├── memory/store.py           # VectorStore (Qdrant — singleton + close())
│   ├── agents/                   # Agentes especializados (architect, code, audio, writer)
│   ├── audio/                    # Engine, STT, TTS, VAD, efeitos, microfone virtual
│   └── telemetry.py              # Prometheus metrics
├── src/
│   ├── core/                     # lifespan, routers, config
│   ├── api/v2/                   # chat SSE (Coraci), OpenVINO, Education
│   ├── education/                # Módulo HistóriaIA (enums, schemas, store)
│   ├── openvino/                 # Módulo OpenVINO (opcional)
│   ├── historia_gen/             # Gerador de atividades de História (CLI próprio)
│   └── drive_audit/              # Auditoria do Google Drive (inventário/apply)
├── web/
│   ├── dashboard/                # React 19 + Vite + TypeScript (12 páginas)
│   └── api/                      # API Python auxiliar do dashboard
├── Aplicativo_Coraci/            # Flask app legado (mantido para compatibilidade)
├── Projetos/                     # Projetos versionados que vivem sob Projetos/
│   ├── leituraia/                # Leitura assistida (pytest próprio)
│   └── web/                      # API Python do projeto web (tests em api/tests/)
├── scripts/                      # Utilitários locais (test_all.sh, chat_local.sh, áudio…)
├── docs/                         # designs, historia_gen, superpowers e troubleshooting
├── tests/                        # Suíte pytest + tests/shell (bats)
├── docker-compose.yml            # 13 serviços com profiles
├── pyproject.toml                # Dependências consolidadas (extras dev e education)
└── .env.example                  # 47 variáveis documentadas
```

> 📌 `Projetos/IA-Lab-Enterprise` e `Projetos/auditoria-github` existem só no
> disco local (listados em `.git/info/exclude`), por isso não aparecem acima.

---

## Troubleshooting

### `ImportError: openvino not found`

O OpenVINO é um módulo **opcional**. O monolito funciona sem ele — os endpoints retornam `503` com `detail="openvino_not_available"`.

```bash
# O grupo atual que inclui OpenVINO também instala dependências de RAG:
pip install -e ".[education]"
```

### `Qdrant connection refused`

O Qdrant é necessário para RAG. Para desenvolvimento, use SQLite:

```bash
# Desabilita RAG via env var:
export IA_LAB_RAG_ENABLED=false
```

Ou inicie o Qdrant via Docker:

```bash
docker run -d -p 6333:6333 qdrant/qdrant
```

### `Redis connection refused`

Redis é opcional. Se não estiver disponível, o cache simplesmente não será usado:

```bash
docker run -d -p 6379:6379 redis:7-alpine
```

### `ModuleNotFoundError` ao importar módulos do monolito

Certifique-se de que o projeto está instalado em modo editável:

```bash
pip install -e ".[dev]"
```

### Porta 8000 já em uso

```bash
uvicorn api.server:app --reload --port 8001
```

### Testes falhando

```bash
# Verifique se as dependências de desenvolvimento estão instaladas:
pip install -e ".[dev]"

# Execute apenas um módulo específico para isolar o problema:
python3 -m pytest tests/test_education_module.py -v
```

### Odysseus falhando com `Failed to create stream fd`

O sandbox do odysseus não monta `/run`, então o hook `im-config` do
`/etc/profile` do host não encontra o socket do journald e escreve três linhas
no stderr; os testes de containment comparam o stdout exato e falham. Não é
regressão do projeto — diagnóstico, reprodução mínima e alternativas
descartadas em
[`docs/troubleshooting/odysseus-sandbox-im-config.md`](docs/troubleshooting/odysseus-sandbox-im-config.md).

### Erro de permissão no Vite

```bash
# O dashboard React requer Node.js ≥ 18
node --version

# Se não tiver, instale via nvm:
curl -o- https://raw.githubusercontent.com/nvm-sh/nvm/v0.40.0/install.sh | bash
nvm install 22
```

---

## Contribuição

1. Faça um fork do projeto
2. Instale as dependências de desenvolvimento:
   ```bash
   pip install -e ".[dev]"
   ```
3. Crie uma branch para sua feature:
   ```bash
   git checkout -b feat/minha-feature
   ```
4. Execute os testes para garantir que tudo está funcionando:
   ```bash
   python3 -m pytest tests/ -v
   ```
5. Faça o commit e abra um Pull Request

### Convenções de código

- **Python:** seguir PEP 8 com line-length 100
- **Formatação:** Ruff format + Ruff lint (automático via `ruff format . && ruff check --fix`)
- **Imports:** Ruff (regra I, padrão do projeto)
- **Tipos:** type hints em todas as funções públicas
- **Testes:** pytest com `asyncio_mode = auto`
- **Documentação:** docstrings em português (projeto brasileiro)
- **Frontend:** TypeScript strict + React 19 + Vite

---

## Licença

MIT License — veja o arquivo [LICENSE](LICENSE) para detalhes.
