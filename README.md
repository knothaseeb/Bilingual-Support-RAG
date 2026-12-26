
# Bilingual Support & Policy RAG Service

An intelligent, bilingual customer support assistant built with Retrieval-Augmented Generation (RAG). The system is designed to answer customer questions using company policies, FAQs, and documentation in English and Roman Urdu.

The project focuses on reliable document retrieval, evidence-based answers, source citations, answerability checking, and safe document lifecycle management.

## Project Overview

Customer support systems often need to answer questions using large collections of company documents. General-purpose language models can produce unsupported answers when they lack the required information.

This project addresses that problem by retrieving relevant information from company documents and using it as evidence when generating responses.

The system is being developed with a reusable architecture so organizations can use their own policies and documentation without rebuilding the core RAG engine.

## Key Features

### Document Processing
- PDF text extraction using PyMuPDF.
- Text chunking with configurable chunk size and overlap.
- Document identification and duplicate detection.
- Document version management.
- Safe document update and deletion workflows.

### Retrieval
- Multilingual semantic embeddings.
- English and Roman Urdu query support.
- Vector storage and similarity search using ChromaDB.
- Active document version filtering.

### Answer Generation
- LLM-powered response generation through Groq.
- OpenAI GPT-OSS 20B model.
- Answers grounded in retrieved document context.
- Source filename and page citations.
- Answerability checking before response generation.
- Abstention when sufficient evidence is unavailable.

### Reliability and Testing
- Unit and integration tests using pytest.
- Document lifecycle testing.
- Retrieval and answerability testing.
- Citation validation.
- Retrieval calibration experiments.

## Technology Stack

| Component | Technology |
|---|---|
| Programming Language | Python 3.12 |
| LLM Inference Provider | Groq |
| Language Model | OpenAI GPT-OSS 20B |
| Embedding Model | multilingual-e5-small |
| Vector Database | ChromaDB |
| Document Processing | PyMuPDF |
| Metadata Storage | SQLite |
| Environment Configuration | python-dotenv |
| Testing | pytest |
| Planned API | FastAPI |
| Planned User Interface | Streamlit |

## Architecture

The current core processing architecture follows this flow:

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
             +-------+-------+
             |               |
          Supported      Insufficient
             |               |
             v               v
       Answer Generation   Abstention
             |
             v
       Citation Validation
             |
             v
        Final Response
```

Document ingestion follows a separate workflow:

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

## Project Structure

```text
Bilingual_Support_RAG/
|
├── src/
│   └── support_rag/
│       ├── ingestion/
│       ├── retrieval/
│       ├── generation/
│       └── rag_pipeline.py
|
├── tests/
├── data/
├── storage/
├── scripts/
├── api/                 # Planned
├── ui/                  # Planned
├── docs/
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

## Getting Started

### 1. Clone the repository

```bash
git clone https://github.com/knothaseeb/Bilingual-Support-RAG.git
cd Bilingual-Support-RAG
```

### 2. Create a virtual environment

Windows PowerShell:

```powershell
python -m venv venv
venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```powershell
python -m pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file in the project root using `.env.example` as a template.

Configure:

```env
GROQ_API_KEY=your_groq_api_key_here
LLM_MODEL=openai/gpt-oss-20b
```

Obtain your API key from the Groq developer console.

**Important:** Never commit your `.env` file or expose API credentials publicly.

### 5. Run the tests

```powershell
pytest tests/ -v --ignore=tests/test_answerability_live.py
```

The live answerability test is excluded because it requires an actual LLM API call.

## Testing

The project includes tests covering:

- PDF document loading.
- Text chunking.
- Embedding generation.
- Vector storage and retrieval.
- LLM client integration.
- Answer generation.
- Answerability classification.
- Citation validation.
- Document registration and versioning.
- Document update and deletion lifecycle.
- RAG pipeline behavior.

The core regression suite has passed **81 tests** in the current development baseline. Test results may change as new functionality is added.

## Current Development Status

The project is actively under development.

### Implemented
- Core document ingestion components.
- Multilingual embedding integration.
- ChromaDB vector storage.
- Semantic retrieval.
- LLM integration.
- Evidence-based answerability checking.
- Citation validation.
- Document registration and version management.
- Safe document update and deletion workflows.
- Automated unit and integration tests.

### Planned
- FastAPI backend and REST endpoints.
- Streamlit customer support interface.
- Document upload and management through the API.
- Bilingual evaluation dataset and quantitative benchmarks.
- Improved security and multi-company isolation.
- Deployment and monitoring.

## Design Goals

- **Grounded responses:** Generate answers using retrieved company documentation.
- **Reliable abstention:** Avoid answering when available evidence is insufficient.
- **Traceability:** Provide source references for generated answers.
- **Multilingual support:** Handle English and Roman Urdu questions.
- **Reusable architecture:** Support different organizations and document collections.
- **Maintainability:** Keep ingestion, retrieval, generation, and application layers modular.

## Author

**Haseeb Malik**

GitHub: https://github.com/knothaseeb

---

*This project is a work in progress. Features and architecture may evolve as development continues.*
