from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import Response

from app.config import settings
from app.models.session import SegmentationSession
from app.schemas.session import (
    SessionInfo,
    SessionResponse,
    DeleteSessionResponse
)
from app.services.session_service import (
    session_service,
    SessionCapacityError
)
from app.utils.image_io import (
    decode_image,
    encode_png,
    ImageValidationError
)


router = APIRouter(
    prefix="/sessions",
    tags=["Sessions"]
)


def to_session_info(
    session: SegmentationSession
) -> SessionInfo:

    return SessionInfo(
        session_id=session.session_id,
        filename=session.filename,
        width=session.width,
        height=session.height,
        format=session.image_format,
        file_size=session.file_size,
        status=session.status,
        initialized=session.initialized,
        mask_version=session.mask_version,
        created_at=session.created_at,
        updated_at=session.updated_at
    )


def get_session_or_404(
    session_id: str
) -> SegmentationSession:

    session = session_service.get(session_id)

    if session is None:
        raise HTTPException(
            status_code=404,
            detail="分割任务不存在或已经过期"
        )

    return session


@router.post(
    "",
    response_model=SessionResponse,
    status_code=201
)
def create_session(
    file: UploadFile = File(...)
):

    try:
        content = file.file.read(
            settings.MAX_UPLOAD_SIZE + 1
        )

        image, image_format = decode_image(content)

        session = session_service.create(
            filename=file.filename or "image",
            image=image,
            image_format=image_format,
            file_size=len(content)
        )

        return SessionResponse(
            data=to_session_info(session)
        )

    except ImageValidationError as exc:

        raise HTTPException(
            status_code=exc.status_code,
            detail=str(exc)
        ) from exc

    except SessionCapacityError as exc:

        raise HTTPException(
            status_code=409,
            detail=str(exc)
        ) from exc

    finally:
        file.file.close()


@router.get(
    "/{session_id}",
    response_model=SessionResponse
)
def get_session(session_id: str):

    session = get_session_or_404(session_id)

    return SessionResponse(
        data=to_session_info(session)
    )


@router.get("/{session_id}/image")
def get_original_image(session_id: str):

    session = get_session_or_404(session_id)

    content = encode_png(session.image)

    return Response(
        content=content,
        media_type="image/png"
    )


@router.delete(
    "/{session_id}",
    response_model=DeleteSessionResponse
)
def delete_session(session_id: str):

    try:
        deleted = session_service.delete(session_id)

    except RuntimeError as exc:

        raise HTTPException(
            status_code=409,
            detail=str(exc)
        ) from exc

    if not deleted:

        raise HTTPException(
            status_code=404,
            detail="分割任务不存在"
        )

    return DeleteSessionResponse(
        message="分割任务已删除"
    )
