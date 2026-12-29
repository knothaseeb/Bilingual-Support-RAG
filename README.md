
# Bilingual Support & Policy RAG Service

A bilingual customer support assistant powered by Retrieval-Augmented Generation (RAG). It answers customer questions using company policies, FAQs, and documentation in English and Roman Urdu.

The project focuses on grounded responses, multilingual retrieval, answerability checking, conflict detection, source traceability, and safe document lifecycle management.

## Project Overview

Customer support systems often need to answer questions using large collections of company documents. General-purpose language models can produce unsupported answers when they lack the required information.

This project addresses that problem by retrieving relevant information from company documents and using it as evidence when generating responses.

The architecture separates document ingestion, retrieval, answer generation, API services, and the user interface to support future reuse across different organizations.

## Key Features

### Document Processing
- PDF text extraction using PyMuPDF.
- Configurable text chunking with overlap.
- Document identification using content hashing.
- Duplicate document detection.
- Document version management.
- Safe document update and deletion workflows.
- SQLite-based document registry.
- PDF upload validation and a 10 MB upload limit.

### Retrieval
- Multilingual semantic embeddings using `intfloat/multilingual-e5-small`.
- English and Roman Urdu query support.
- Vector storage and similarity search using ChromaDB.
- Active document version filtering.

### Answer Generation and Reliability
- LLM inference through Groq.
- OpenAI GPT-OSS 20B model.
- Answers grounded in retrieved document context.
- Source filename and page references in backend responses.
- Answerability checking before generation.
- Abstention when sufficient evidence is unavailable.
- Detection and explanation of conflicting policy information.
- Citation validation.

### Backend API
- FastAPI REST API.
- Health-check endpoint.
- Document upload, listing, and deletion endpoints.
- Chat endpoint.
- Shared application-level RAG pipeline.
- Blocking ingestion and chat operations moved to worker threads.

### User Interface
- Streamlit customer support interface.
- English and Roman Urdu question entry.
- Suggested questions.
- Conversation history within the current Streamlit session.
- Copy-answer functionality.
- Document upload and management workspace.
- Customer-facing answers hide source references.

### Evaluation and Testing
- Bilingual retrieval evaluation using a custom benchmark.
- Recall@1, Recall@3, and Mean Reciprocal Rank (MRR).
- Live answerability classification evaluation using Groq.
- English and Roman Urdu evaluation questions.
- Unit and integration tests using pytest.
- Document lifecycle, API, retrieval, and citation testing.

## Technology Stack

| Component | Technology |
|---|---|
| Programming Language | Python 3.12 |
| LLM Inference Provider | Groq |
| Language Model | OpenAI GPT-OSS 20B |
| Embedding Model | intfloat/multilingual-e5-small |
| Vector Database | ChromaDB |
| Metadata Storage | SQLite |
| Document Processing | PyMuPDF |
| Backend API | FastAPI |
| Frontend | Streamlit |
| HTTP Client | HTTPX |
| Environment Configuration | python-dotenv |
| Testing | pytest |

## Architecture

### Question Answering

```text
              Customer Question
                      |
                      v
               Query Embedding
                      |
                      v
               Vector Retrieval
                      |
                      v
              Retrieved Context
                      |
                      v
             Answerability Check
                      |
          +-----------+-----------+
          |           |           |
          v           v           v
      Supported  Insufficient  Conflicting
          |           |           |
          v           v           v
       Generate   Abstention   Explain Conflict
        Answer
          |
          v
    Citation Validation
          |
          v
     Final Response
```

### Document Ingestion

```text
          Company PDF Documents
                    |
                    v
              PDF Extraction
                    |
                    v
               Text Chunking
                    |
                    v
          Multilingual Embeddings
                    |
                    v
                ChromaDB
                    |
                    v
             SQLite Registry
```

### Application Architecture

```text
             Streamlit Frontend
                     |
                     v
                 FastAPI
                     |
          +----------+----------+
          |                     |
          v                     v
      Chat Routes          Document Routes
          |                     |
          v                     v
       RAG Pipeline       Document Storage
          |
    +-----+----------------------+
    |              |             |
    v              v             v
 Retrieval     Generation    Answerability
    |              |             |
    v              v             v
 ChromaDB       Groq API      LLM Client
    |
    v
 SQLite Document Registry
```

## Project Structure

```text
Bilingual_Support_RAG/
|
|-- api/
|   |-- routes/
|   |   |-- chat.py
|   |   |-- documents.py
|   |   |-- health.py
|   |-- schemas/
|   |-- services/
|   |-- dependencies.py
|   |-- main.py
|
|-- src/
|   |-- support_rag/
|       |-- ingestion/
|       |-- retrieval/
|       |-- generation/
|       |-- rag_pipeline.py
|
|-- ui/
|   |-- app.py
|   |-- answer_formatting.py
|
|-- evaluation/
|   |-- dataset.json
|   |-- unsupported_questions.json
|   |-- metrics.py
|   |-- runner.py
|   |-- answerability_runner.py
|
|-- tests/
|-- data/
|-- scripts/
|-- .streamlit/
|   |-- config.toml
|
|-- .env.example
|-- .gitignore
|-- pyproject.toml
|-- requirements.txt
|-- README.md
```

## Getting Started

### 1. Clone the repository

```powershell
git clone https://github.com/knothaseeb/Bilingual-Support-RAG.git
cd Bilingual-Support-RAG
```

### 2. Create and activate a virtual environment

```powershell
python -m venv venv
venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```powershell
python -m pip install -r requirements.txt
python -m pip install -e .
```

### 4. Configure environment variables

Create a `.env` file in the project root using `.env.example` as a template.

Configure the following values:

```env
GROQ_API_KEY=your_groq_api_key_here
LLM_MODEL=openai/gpt-oss-20b
```

Obtain an API key from the Groq developer console.

**Security:** Never commit your `.env` file or expose API credentials publicly.

### 5. Start the backend

Open Terminal 1 from the project root with the virtual environment activated:

```powershell
uvicorn api.main:app --reload
```

The FastAPI service runs at:

`http://127.0.0.1:8000`

Interactive API documentation:

`http://127.0.0.1:8000/docs`

Health check:

`http://127.0.0.1:8000/health`

### 6. Start the frontend

Open Terminal 2, activate the same virtual environment, and run:

```powershell
python -m streamlit run ui/app.py
```

Streamlit will display the local address for the application, normally:

`http://localhost:8501`

Keep the backend running while using the frontend.

## Evaluation

The project includes separate retrieval and answerability evaluation workflows.

### Evaluation Datasets

| Dataset | Questions | Purpose |
|---|---:|---|
| Supported retrieval dataset | 20 | Measure retrieval of relevant policy pages |
| Answerability dataset | 13 | Measure supported and insufficient classifications |

The supported retrieval dataset contains 10 English and 10 Roman Urdu questions.

The answerability dataset contains 11 English and 2 Roman Urdu questions, including answerable questions requiring a negative response and questions for which the documents do not provide sufficient information.

### 1. Run Retrieval Evaluation

From Terminal 3:

```powershell
python -m evaluation.runner
```

This workflow:
- Loads the synthetic evaluation policy documents.
- Generates document chunks and embeddings.
- Recreates a dedicated evaluation vector database.
- Evaluates supported questions.
- Reports Recall@1, Recall@3, and MRR.
- Displays retrieval observations for unsupported questions.

The evaluation database is separate from the application's document database.

### 2. Run Answerability Evaluation

Run the retrieval evaluation first to prepare the evaluation database.

Then execute:

```powershell
python -m evaluation.answerability_runner
```

This workflow:
- Retrieves context for each evaluation question.
- Sends each question and its retrieved context to the live Groq answerability checker.
- Compares the predicted classification with the expected classification.
- Reports overall, language-specific, and category-specific accuracy.

**Note:** This evaluation makes one live Groq API request per question and requires valid environment configuration.

### Benchmark Results

Results from the initial synthetic evaluation:

**Retrieval evaluation**

| Metric | Overall | English | Roman Urdu |
|---|---:|---:|---:|
| Questions | 20 | 10 | 10 |
| Recall@1 | 100% | 100% | 100% |
| Recall@3 | 100% | 100% | 100% |
| MRR | 1.0000 | 1.0000 | 1.0000 |

**Answerability evaluation**

| Group | Correct | Accuracy |
|---|---:|---:|
| Overall | 13/13 | 100% |
| English | 11/11 | 100% |
| Roman Urdu | 2/2 | 100% |
| Related unsupported | 6/6 | 100% |
| Unrelated | 7/7 | 100% |

These results reflect the current small synthetic benchmark. They should not be interpreted as proof of production-level retrieval or answerability accuracy.

### Regression Tests

Run the automated regression suite from Terminal 3:

```powershell
pytest tests/ -v --ignore=tests/test_answerability_live.py
```

The live answerability test is excluded because it requires actual LLM API calls.

**Latest verified result: 131 passed.**

Test coverage includes:
- PDF document loading.
- Text chunking.
- Embedding generation.
- Vector storage and retrieval.
- LLM client integration.
- Answer generation.
- Answerability classification.
- Conflicting policy detection.
- Citation validation.
- Document registration and versioning.
- Document update and deletion lifecycle.
- API endpoints and document storage.
- RAG pipeline behavior.
- Evaluation metrics.
- Customer-facing answer formatting.

## Current Development Status

### Implemented
- Core RAG pipeline.
- PDF ingestion and text extraction.
- Multilingual embedding integration.
- ChromaDB vector storage.
- Semantic retrieval.
- Groq LLM integration.
- Evidence-based answerability checking.
- Unsupported-question abstention.
- Conflicting policy detection and explanation.
- Citation validation.
- SQLite document registration and version management.
- Safe document update and deletion workflows.
- FastAPI backend and REST endpoints.
- Streamlit frontend and document management workspace.
- Retrieval and answerability evaluation benchmarks.
- Automated unit and integration tests.

### Remaining Development
- Authentication and role-based authorization.
- Production security and operational safeguards.
- Docker configuration and deployment preparation.
- Final documentation and release verification.

Multi-company data isolation and more extensive enterprise capabilities are future extensions rather than part of the current implementation.

## Design Goals

- **Grounded responses:** Use retrieved company documentation as evidence.
- **Reliable abstention:** Avoid unsupported answers.
- **Conflict awareness:** Identify conflicting information rather than arbitrarily choosing a policy.
- **Traceability:** Preserve source references in backend responses.
- **Multilingual support:** Handle English and Roman Urdu questions.
- **Reusable architecture:** Support future organization-specific document collections.
- **Maintainability:** Keep application layers modular and independently testable.

## Limitations

This is an actively developed portfolio project, not a production-certified customer support platform.

Authentication, role-based authorization, multi-company isolation, and production deployment safeguards have not yet been implemented.

Conversation history is currently maintained within the Streamlit session rather than persisted in a database.

Conflict detection and answerability classification rely on LLM judgments and require broader evaluation before production use.

The current evaluation uses a small synthetic policy dataset. Larger, independently prepared datasets and real-world company documents are needed for more reliable performance assessment.

## Author

**Haseeb Malik**

GitHub: https://github.com/knothaseeb

---

*This project is a work in progress. Features and architecture may evolve as development continues.*
