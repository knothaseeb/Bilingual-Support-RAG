
from pathlib import Path

from fastapi import (
    APIRouter,
    Depends,
    File,
    HTTPException,
    UploadFile
)
from starlette.concurrency import run_in_threadpool

from api.dependencies import (
    get_document_storage,
    get_rag_pipeline
)


router = APIRouter(
    prefix="/documents",
    tags=["Documents"]
)


@router.post("/upload")
async def upload_document(
    file: UploadFile = File(...),
    pipeline=Depends(get_rag_pipeline),
    document_storage=Depends(get_document_storage)
):
    try:
        result = await document_storage.upload_and_ingest(
            file,
            pipeline
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc)
        ) from exc

    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail="Document upload or ingestion failed."
        ) from exc

    if result.get("status") == "duplicate":
        raise HTTPException(
            status_code=409,
            detail=result
        )

    return {
        "filename": file.filename,
        **result
    }


@router.get("")
def list_documents(
    pipeline=Depends(get_rag_pipeline)
):
    documents = pipeline.document_registry.list_documents()

    return {
        "documents": documents,
        "total": len(documents)
    }


@router.delete("/{document_id}")
async def delete_document(
    document_id: str,
    pipeline=Depends(get_rag_pipeline),
    document_storage=Depends(get_document_storage)
):
    registry = pipeline.document_registry

    document = registry.get_document(document_id)

    if document is None:
        raise HTTPException(
            status_code=404,
            detail="Document not found."
        )

    stored_path = Path(
        document["file_path"]
    ).resolve()

    managed_directory = document_storage.storage_path.resolve()

    result = await run_in_threadpool(
        pipeline.delete_document,
        document_id
    )

    if result.get("status") != "deleted":
        return result

    # Only remove files owned by this API's document storage.
    if stored_path.is_relative_to(managed_directory):
        try:
            stored_path.unlink(missing_ok=True)
        except OSError:
            result["file_cleanup_pending"] = True

    return result
