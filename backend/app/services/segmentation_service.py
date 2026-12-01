from time import perf_counter
import cv2

from app.config import settings
from app.core.grabcut import GrabCutEngine, IterationRecord
from app.core.mask_manager import MaskManager
from app.models.session import SegmentationSession
from app.schemas.segmentation import (
    InitializeRequest, RefineRequest, SegmentationResult,
    IterationMetric, Stroke,
)

class SegmentationValidationError(Exception):
    pass

class SegmentationBusyError(Exception):
    pass

class SegmentationService:
    @staticmethod
    def validate_rectangle(session: SegmentationSession, rectangle: tuple[int, int, int, int]) -> None:
        x, y, width, height = rectangle
        if x < 0 or y < 0:
            raise SegmentationValidationError("矩形坐标不能为负数")
        if width <= 0 or height <= 0:
            raise SegmentationValidationError("矩形宽度和高度必须大于零")
        if x + width > session.width or y + height > session.height:
            raise SegmentationValidationError("矩形选区超出图像范围")
        if width * height < 5:
            raise SegmentationValidationError("矩形选区面积过小")
        if session.width * session.height - width * height < 5:
            raise SegmentationValidationError("矩形外必须保留足够的背景像素")

    @staticmethod
    def validate_strokes(session: SegmentationSession, strokes: list[Stroke]) -> None:
        total_points = sum(len(stroke.points) for stroke in strokes)
        if total_points > 50000:
            raise SegmentationValidationError("标注点数量超过限制")
        for stroke in strokes:
            for point in stroke.points:
                if point.x >= session.width or point.y >= session.height:
                    raise SegmentationValidationError("画笔坐标超出图像范围")

    @staticmethod
    def build_result(session: SegmentationSession, processing_time_ms: float) -> SegmentationResult:
        base_url = f"{settings.API_PREFIX}/sessions/{session.session_id}"
        metrics = [
            IterationMetric(
                **item,
                mask_url=f"{base_url}/iterations/{index}/mask?v={session.mask_version}",
            )
            for index, item in enumerate(session.iteration_history)
        ]
        return SegmentationResult(
            session_id=session.session_id,
            status="segmented",
            mask_version=session.mask_version,
            iterations=len(session.iteration_history),
            processing_time_ms=round(processing_time_ms, 2),
            foreground_ratio=round(MaskManager.foreground_ratio(session.mask), 6),
            mask_url=f"{base_url}/mask?v={session.mask_version}",
            result_url=f"{base_url}/result?v={session.mask_version}",
            iteration_history=metrics,
            stop_reason=session.iteration_stop_reason,
            adaptive=session.iteration_adaptive,
        )

    @staticmethod
    def initialize(session: SegmentationSession, request: InitializeRequest) -> SegmentationResult:
        return SegmentationService._segment(session, request, refine=False)

    @staticmethod
    def refine(session: SegmentationSession, request: RefineRequest) -> SegmentationResult:
        return SegmentationService._segment(session, request, refine=True)

    @staticmethod
    def _segment(session: SegmentationSession, request: InitializeRequest | RefineRequest, refine: bool) -> SegmentationResult:
        rectangle = (request.rectangle.x, request.rectangle.y, request.rectangle.width, request.rectangle.height)
        SegmentationService.validate_rectangle(session, rectangle)
        if not session.lock.acquire(blocking=False):
            raise SegmentationBusyError("当前任务正在处理中")
        try:
            if refine:
                # A refinement request may be the first segmentation pass when
                # the user has already drawn foreground/background strokes.
                SegmentationService.validate_strokes(session, request.strokes)
            start_time = perf_counter()
            if refine and request.strokes:
                run = GrabCutEngine.refine(
                    image=session.image, rectangle=rectangle, strokes=request.strokes,
                    iterations=request.iterations, adaptive=request.adaptive,
                    convergence_threshold=request.convergence_threshold,
                    stable_iterations=request.stable_iterations,
                    previous_mask=session.mask if session.rectangle == rectangle else None,
                    previous_bgd_model=session.bgd_model if session.rectangle == rectangle else None,
                    previous_fgd_model=session.fgd_model if session.rectangle == rectangle else None,
                    reuse_model=(session.rectangle == rectangle and session.mask is not None),
                )
            else:
                run = GrabCutEngine.initialize(
                    image=session.image, rectangle=rectangle,
                    iterations=request.iterations, adaptive=request.adaptive,
                    convergence_threshold=request.convergence_threshold,
                    stable_iterations=request.stable_iterations,
                )
            processing_time_ms = (perf_counter() - start_time) * 1000

            # Commit the new result atomically only after every iteration succeeds.
            session.mask = run.mask
            session.bgd_model = run.bgd_model
            session.fgd_model = run.fgd_model
            session.rectangle = rectangle
            session.initialized = True
            session.mask_version += 1
            session.iteration_snapshots = run.snapshots
            session.iteration_history = [
                {
                    "iteration": item.iteration,
                    "mask_change_rate": item.mask_change_rate,
                    "foreground_ratio": item.foreground_ratio,
                    "processing_time_ms": item.processing_time_ms,
                    "total_time_ms": item.total_time_ms,
                }
                for item in run.history
            ]
            session.iteration_stop_reason = run.stop_reason
            session.iteration_adaptive = request.adaptive
            session.touch()
            return SegmentationService.build_result(session, processing_time_ms)
        finally:
            session.lock.release()

segmentation_service = SegmentationService()
