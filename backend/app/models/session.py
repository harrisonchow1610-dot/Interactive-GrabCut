from dataclasses import dataclass, field
from datetime import datetime, timezone
from threading import Lock

import numpy as np


@dataclass
class SegmentationSession:
    session_id: str
    filename: str
    image: np.ndarray
    image_format: str
    file_size: int

    # GrabCut 算法状态
    mask: np.ndarray | None = None

    bgd_model: np.ndarray = field(
        default_factory=lambda: np.zeros(
            (1, 65), dtype=np.float64
        )
    )

    fgd_model: np.ndarray = field(
        default_factory=lambda: np.zeros(
            (1, 65), dtype=np.float64
        )
    )

    rectangle: tuple[int, int, int, int] | None = None

    initialized: bool = False
    mask_version: int = 0

    # Bounded, downscaled per-iteration previews (not used by GrabCut).
    iteration_snapshots: list[np.ndarray] = field(default_factory=list, repr=False)
    iteration_history: list[dict] = field(default_factory=list)
    iteration_stop_reason: str = ""
    iteration_adaptive: bool = False

    # 任务时间
    created_at: datetime = field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    updated_at: datetime = field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    # 并发控制
    lock: Lock = field(
        default_factory=Lock,
        repr=False
    )

    @property
    def width(self) -> int:
        return self.image.shape[1]

    @property
    def height(self) -> int:
        return self.image.shape[0]

    @property
    def status(self) -> str:
        if self.initialized:
            return "segmented"

        return "uploaded"

    def touch(self) -> None:
        self.updated_at = datetime.now(timezone.utc)
