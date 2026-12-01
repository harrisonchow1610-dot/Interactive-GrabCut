"""GrabCut execution with per-iteration metrics and bounded preview snapshots."""
from dataclasses import dataclass
from time import perf_counter

import cv2
import numpy as np

from app.core.mask_manager import MaskManager
from app.schemas.segmentation import Stroke


class GrabCutError(Exception):
    pass


@dataclass
class IterationRecord:
    iteration: int
    mask_change_rate: float
    foreground_ratio: float
    processing_time_ms: float
    total_time_ms: float


@dataclass
class GrabCutRun:
    mask: np.ndarray
    bgd_model: np.ndarray
    fgd_model: np.ndarray
    history: list[IterationRecord]
    snapshots: list[np.ndarray]
    stop_reason: str


class GrabCutEngine:
    PREVIEW_MAX_SIDE = 640

    @staticmethod
    def _preview(mask: np.ndarray) -> np.ndarray:
        binary = MaskManager.to_binary(mask)
        h, w = binary.shape
        scale = min(1.0, GrabCutEngine.PREVIEW_MAX_SIDE / max(h, w))
        if scale < 1.0:
            binary = cv2.resize(
                binary,
                (max(1, round(w * scale)), max(1, round(h * scale))),
                interpolation=cv2.INTER_NEAREST,
            )
        return binary

    @staticmethod
    def _run(
        image: np.ndarray,
        mask: np.ndarray,
        bgd_model: np.ndarray,
        fgd_model: np.ndarray,
        iterations: int,
        init_mode: int,
        rectangle: tuple[int, int, int, int] | None = None,
        adaptive: bool = False,
        convergence_threshold: float = 0.5,
        stable_iterations: int = 2,
    ) -> GrabCutRun:
        history: list[IterationRecord] = []
        snapshots: list[np.ndarray] = []
        previous = MaskManager.to_binary(mask)
        stable_count = 0
        started = perf_counter()
        stop_reason = "达到固定迭代次数" if not adaptive else "达到最大迭代次数"

        try:
            for index in range(iterations):
                lap = perf_counter()
                if index == 0:
                    cv2.grabCut(
                        image, mask, rectangle, bgd_model, fgd_model, 1, init_mode
                    )
                else:
                    cv2.grabCut(
                        image, mask, None, bgd_model, fgd_model, 1, cv2.GC_EVAL
                    )

                current = MaskManager.to_binary(mask)
                change_rate = float(np.count_nonzero(current != previous) / current.size * 100.0)
                foreground_ratio = float(np.count_nonzero(current) / current.size)
                elapsed = (perf_counter() - lap) * 1000.0
                total_elapsed = (perf_counter() - started) * 1000.0

                history.append(IterationRecord(
                    iteration=index + 1,
                    mask_change_rate=round(change_rate, 6),
                    foreground_ratio=round(foreground_ratio, 6),
                    processing_time_ms=round(elapsed, 2),
                    total_time_ms=round(total_elapsed, 2),
                ))
                snapshots.append(GrabCutEngine._preview(mask))
                previous = current

                if adaptive and index > 0 and change_rate <= convergence_threshold:
                    stable_count += 1
                else:
                    stable_count = 0

                if adaptive and stable_count >= stable_iterations:
                    stop_reason = f"蒙版变化率连续 {stable_iterations} 轮低于阈值"
                    break
        except cv2.error as exc:
            raise GrabCutError("GrabCut 分割迭代失败") from exc

        return GrabCutRun(mask, bgd_model, fgd_model, history, snapshots, stop_reason)

    @staticmethod
    def initialize(
        image: np.ndarray,
        rectangle: tuple[int, int, int, int],
        iterations: int = 5,
        adaptive: bool = False,
        convergence_threshold: float = 0.5,
        stable_iterations: int = 2,
    ) -> GrabCutRun:
        height, width = image.shape[:2]
        mask = np.zeros((height, width), dtype=np.uint8)
        bgd_model = np.zeros((1, 65), dtype=np.float64)
        fgd_model = np.zeros((1, 65), dtype=np.float64)
        return GrabCutEngine._run(
            image, mask, bgd_model, fgd_model, iterations,
            cv2.GC_INIT_WITH_RECT, rectangle, adaptive,
            convergence_threshold, stable_iterations,
        )

    @staticmethod
    def refine(
        image: np.ndarray,
        rectangle: tuple[int, int, int, int],
        strokes: list[Stroke],
        iterations: int = 5,
        adaptive: bool = False,
        convergence_threshold: float = 0.5,
        stable_iterations: int = 2,
        previous_mask: np.ndarray | None = None,
        previous_bgd_model: np.ndarray | None = None,
        previous_fgd_model: np.ndarray | None = None,
        reuse_model: bool = False,
    ) -> GrabCutRun:
        height, width = image.shape[:2]
        x, y, rect_width, rect_height = rectangle
        if reuse_model and previous_mask is not None:
            mask = previous_mask.copy()
            bgd_model = previous_bgd_model.copy()
            fgd_model = previous_fgd_model.copy()
            init_mode = cv2.GC_EVAL
        else:
            mask = np.full((height, width), cv2.GC_BGD, dtype=np.uint8)
            mask[y:y + rect_height, x:x + rect_width] = cv2.GC_PR_FGD
            bgd_model = np.zeros((1, 65), dtype=np.float64)
            fgd_model = np.zeros((1, 65), dtype=np.float64)
            init_mode = cv2.GC_INIT_WITH_MASK
        mask = MaskManager.apply_strokes(mask, strokes)

        foreground_count = np.count_nonzero(
            (mask == cv2.GC_FGD) | (mask == cv2.GC_PR_FGD)
        )
        background_count = np.count_nonzero(
            (mask == cv2.GC_BGD) | (mask == cv2.GC_PR_BGD)
        )
        if foreground_count < 5:
            raise GrabCutError("前景像素不足，请增加前景标记")
        if background_count < 5:
            raise GrabCutError("背景像素不足，请增加背景标记")

        # Reuse trained GMMs when the rectangle/session state is unchanged.
        # A changed rectangle requires a fresh GC_INIT_WITH_MASK pass.
        return GrabCutEngine._run(
            image, mask, bgd_model, fgd_model, iterations,
            init_mode, None, adaptive,
            convergence_threshold, stable_iterations,
        )
