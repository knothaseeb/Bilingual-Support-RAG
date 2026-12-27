
from contextlib import asynccontextmanager

from fastapi import FastAPI

from support_rag.rag_pipeline import RAGPipeline

from api.routes.health import router as health_router
from api.routes.documents import router as documents_router
from api.routes.chat import router as chat_router

from api.services.document_storage import DocumentStorage


def create_app(
    pipeline_factory=RAGPipeline,
    storage_factory=DocumentStorage
):
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.rag_pipeline = pipeline_factory()
        app.state.document_storage = storage_factory()

        yield

    app = FastAPI(
        title="Bilingual Support & Policy RAG Service",
        description=(
            "A bilingual customer support API "
            "powered by Retrieval-Augmented Generation."
        ),
        version="1.0.0",
        lifespan=lifespan
    )

    app.include_router(health_router)
    app.include_router(documents_router)
    app.include_router(chat_router)

    return app


app = create_app()
