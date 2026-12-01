from fastapi import APIRouter, HTTPException
from fastapi.responses import Response

from app.api.routes_sessions import get_session_or_404

from app.core.grabcut import GrabCutError
from app.core.mask_manager import MaskManager
from app.core.image_processor import ImageProcessor

from app.schemas.segmentation import (
    InitializeRequest,
    RefineRequest,
    SegmentationResponse
)

from app.services.segmentation_service import (
    segmentation_service,
    SegmentationValidationError,
    SegmentationBusyError
)

from app.utils.image_io import encode_png


router = APIRouter(
    prefix="/sessions",
    tags=["Segmentation"]
)


@router.post(
    "/{session_id}/initialize",
    response_model=SegmentationResponse
)
def initialize_segmentation(
    session_id: str,
    request: InitializeRequest
):

    session = get_session_or_404(session_id)

    try:

        result = segmentation_service.initialize(
            session,
            request
        )

        return SegmentationResponse(
            data=result
        )

    except SegmentationValidationError as exc:

        raise HTTPException(
            status_code=400,
            detail=str(exc)
        ) from exc

    except SegmentationBusyError as exc:

        raise HTTPException(
            status_code=409,
            detail=str(exc)
        ) from exc

    except GrabCutError as exc:

        raise HTTPException(
            status_code=500,
            detail=str(exc)
        ) from exc


@router.put(
    "/{session_id}/refine",
    response_model=SegmentationResponse
)
def refine_segmentation(
    session_id: str,
    request: RefineRequest
):

    session = get_session_or_404(session_id)

    try:

        result = segmentation_service.refine(
            session,
            request
        )

        return SegmentationResponse(
            data=result
        )

    except SegmentationValidationError as exc:

        raise HTTPException(
            status_code=400,
            detail=str(exc)
        ) from exc

    except SegmentationBusyError as exc:

        raise HTTPException(
            status_code=409,
            detail=str(exc)
        ) from exc

    except GrabCutError as exc:

        raise HTTPException(
            status_code=422,
            detail=str(exc)
        ) from exc


@router.get("/{session_id}/mask")
def get_mask(session_id: str):

    session = get_session_or_404(session_id)

    with session.lock:

        if session.mask is None:

            raise HTTPException(
                status_code=409,
                detail="请先执行图像分割"
            )

        binary_mask = MaskManager.to_binary(
            session.mask
        )

    content = encode_png(binary_mask)

    return Response(
        content=content,
        media_type="image/png",
        headers={
            "Cache-Control": "no-store"
        }
    )


@router.get("/{session_id}/result")
def get_result(session_id: str):

    session = get_session_or_404(session_id)

    with session.lock:

        if session.mask is None:

            raise HTTPException(
                status_code=409,
                detail="请先执行图像分割"
            )

        binary_mask = MaskManager.to_binary(
            session.mask
        )

        result = ImageProcessor.extract_foreground(
            session.image,
            binary_mask
        )

    content = encode_png(result)

    return Response(
        content=content,
        media_type="image/png",
        headers={
            "Cache-Control": "no-store"
        }
    )


@router.get("/{session_id}/iterations/{iteration}/mask")
def get_iteration_mask(session_id: str, iteration: int):
    """Return the bounded preview snapshot for a zero-based iteration index."""
    session = get_session_or_404(session_id)
    with session.lock:
        if iteration < 0 or iteration >= len(session.iteration_snapshots):
            raise HTTPException(status_code=404, detail="迭代预览不存在")
        snapshot = session.iteration_snapshots[iteration].copy()
    content = encode_png(snapshot)
    return Response(content=content, media_type="image/png", headers={"Cache-Control": "no-store"})
