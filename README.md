# Bilingual Support & Policy RAG Service

A bilingual, document-based customer support assistant powered by Retrieval-Augmented Generation (RAG). It allows organizations to upload their PDF documents and ask questions about the information contained in them in English and Roman Urdu.

The system retrieves relevant information from uploaded documents and uses that information to generate evidence-grounded answers. It also includes answerability checking, conflicting-information detection, citation validation, and document version management.

**Technology Stack:** Python 3.12 · FastAPI · Streamlit · ChromaDB · SQLite · Groq

**Language Model:** OpenAI GPT-OSS 20B

**Embedding Model:** `intfloat/multilingual-e5-small`

**Supported Languages:** English and Roman Urdu

**PDF Upload Limit:** 10 MB per file

**Automated Tests:** 132 passing

**Retrieval Benchmark:** 100% Recall@1 and Recall@3 on a 20-question synthetic dataset.

## Application Demo

### Document Upload & Management

Users can upload PDF documents and manage their availability in the application.

![Document Upload and Management](docs/images/document-upload.png)

### Chat Interface

Users can ask questions about uploaded documents in English or Roman Urdu.

![Bilingual Chat Interface](docs/images/chat-interface.png)

## What Can This Application Do With an Uploaded PDF?

The application is designed for organizations that need to make information in their documents accessible through a question-answering interface.

For example, a company can upload its existing PDF documents, and employees or customers can ask questions about their contents instead of manually searching through lengthy documents.

### Supported Document Types and Use Cases

The system can work with text-based PDFs containing information such as:

| Uploaded PDF | Example questions the application can answer |
|---|---|
| HR and employee policies | What is the annual leave entitlement? What is the leave approval process? |
| Human rights policies | What measures does the company take to prevent forced labour and human trafficking? |
| Refund and return policies | What is the refund period? Under what conditions can a customer return a product? |
| Company rules and regulations | What are the employee responsibilities described in the document? |
| Terms and conditions | What conditions apply to using the company's services? |
| Product documentation | What features, specifications, or usage instructions are mentioned? |
| Service documentation | What steps are required to request or use a particular service? |
| FAQs and support guides | How can a customer resolve a particular issue? |

These are examples of suitable document content, not a guarantee that every question can be answered. The answer depends on whether the uploaded PDF contains sufficient relevant information.

### Example Workflow

1. Upload a company's Human Rights Policy PDF.
2. The application extracts its text and divides it into smaller overlapping chunks.
3. The chunks are converted into multilingual embeddings and stored in ChromaDB.
4. A user asks a question, such as: "What measures does the company take to prevent forced labour?"
5. The application retrieves relevant sections from the uploaded document.
6. An answerability check determines whether the retrieved information provides sufficient evidence.
7. The language model generates an answer using the retrieved context.
8. Citation validation checks the source references before the response is returned.

Users can ask questions in English or Roman Urdu.

### Important Boundaries

- The application answers questions using uploaded documents; it does not independently know a company's internal policies.
- It does not train or fine-tune the language model on uploaded PDFs. It retrieves relevant document content at query time.
- If the documents do not contain sufficient information, the application can abstain rather than invent an answer.
- If uploaded documents contain conflicting policy information, the application can identify and explain the conflict.
- Only text-based PDFs with extractable text are currently supported. Scanned PDFs and image-only documents requiring OCR are not supported.
- The application does not guarantee that every generated answer is correct. Answerability and conflict detection rely on language-model judgments and require further real-world evaluation.

## Project Overview

Customer support systems often need to answer questions using large collections of company documents. General-purpose language models can produce unsupported answers when they lack the required information.

This project addresses that problem by retrieving relevant information from uploaded company documents and using it as evidence when generating responses.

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
Bilingual-Support-RAG/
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

### Prerequisites

- Python 3.12
- Git
- A Groq API key

### 1. Clone the repository

```bash
git clone https://github.com/knothaseeb/Bilingual-Support-RAG.git
cd Bilingual-Support-RAG
```

### 2. Create and activate a virtual environment

**Windows PowerShell:**

```powershell
python -m venv venv
venv\Scripts\Activate.ps1
```

**macOS / Linux:**

```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install dependencies

```bash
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

Obtain an API key from the [Groq Developer Console](https://console.groq.com/).

**Security:** Never commit your `.env` file or expose API credentials publicly.

### 5. Start the backend

Open Terminal 1 from the project root with the virtual environment activated:

```bash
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

```bash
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

```bash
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

```bash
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

**Retrieval Evaluation**

| Metric | Overall | English | Roman Urdu |
|---|---:|---:|---:|
| Questions | 20 | 10 | 10 |
| Recall@1 | 100% | 100% | 100% |
| Recall@3 | 100% | 100% | 100% |
| MRR | 1.0000 | 1.0000 | 1.0000 |

**Answerability Evaluation**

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

```bash
pytest tests/ -v --ignore=tests/test_answerability_live.py
```

The live answerability test is excluded because it requires actual LLM API calls.

**Latest verified result: 132 passed.**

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

## Roadmap

The following improvements are planned for future development:

- **Authentication and Authorization:** Introduce user authentication and role-based access control.
- **Multi-Company Data Isolation:** Support separate document collections and data boundaries for different organizations.
- **OCR Support:** Add Optical Character Recognition as a fallback for scanned PDFs and image-based documents that do not contain extractable text.
- **Expanded Multilingual Evaluation:** Increase Roman Urdu answerability test coverage and evaluate additional language variations.
- **Production Deployment:** Introduce Docker configuration, deployment preparation, and additional security and operational safeguards.

## Limitations

This is an actively developed portfolio project, not a production-certified customer support platform.

Authentication, role-based authorization, multi-company isolation, and production deployment safeguards have not yet been implemented.

Conversation history is currently maintained within the Streamlit session rather than persisted in a database.

Conflict detection and answerability classification rely on LLM judgments and require broader evaluation before production use.

The current evaluation uses a small synthetic policy dataset. Larger, independently prepared datasets and real-world company documents are needed for more reliable performance assessment.

The current PDF ingestion pipeline extracts digitally stored text. Scanned image-based PDFs requiring OCR are not yet supported.

## Author

**Haseeb Malik**

GitHub: https://github.com/knothaseeb

---

*This project is actively developed, with additional reliability, evaluation, and deployment improvements planned.*
