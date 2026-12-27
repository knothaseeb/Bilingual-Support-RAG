
from fastapi import Request


def get_rag_pipeline(request: Request):
    return request.app.state.rag_pipeline


def get_document_storage(request: Request):
    return request.app.state.document_storage
