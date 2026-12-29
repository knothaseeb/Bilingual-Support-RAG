
import logging

from fastapi import APIRouter, Depends, HTTPException
from starlette.concurrency import run_in_threadpool

from api.dependencies import get_rag_pipeline
from api.schemas.chat import ChatRequest


logger = logging.getLogger(__name__)

router = APIRouter(prefix="/chat", tags=["Chat"])


@router.post("")
async def chat(
    request: ChatRequest,
    pipeline=Depends(get_rag_pipeline)
):
    if not request.question.strip():
        raise HTTPException(
            status_code=400,
            detail="Question cannot be empty."
        )

    try:
        result = await run_in_threadpool(
            pipeline.ask,
            request.question,
            request.top_k
        )
        return result

    except ValueError as exc:
        logger.warning("Chat request validation error: %s", exc)
        raise HTTPException(
            status_code=400,
            detail=str(exc)
        ) from exc

    except Exception:
        logger.exception("Unexpected error while processing chat request.")
        raise HTTPException(
            status_code=500,
            detail="The chat request could not be processed."
        )
