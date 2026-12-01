import cv2
import numpy as np

from app.schemas.segmentation import Stroke


class MaskManager:

    @staticmethod
    def to_binary(
        mask: np.ndarray
    ) -> np.ndarray:

        foreground = (
            (mask == cv2.GC_FGD)
            | (mask == cv2.GC_PR_FGD)
        )

        return foreground.astype(np.uint8) * 255

    @staticmethod
    def foreground_ratio(
        mask: np.ndarray
    ) -> float:

        binary_mask = MaskManager.to_binary(mask)

        foreground_pixels = np.count_nonzero(
            binary_mask
        )

        return float(
            foreground_pixels / binary_mask.size
        )

    @staticmethod
    def apply_stroke(
        mask: np.ndarray,
        stroke: Stroke
    ) -> None:

        if stroke.type == "foreground":
            label = cv2.GC_FGD
        else:
            label = cv2.GC_BGD

        points = [
            (point.x, point.y)
            for point in stroke.points
        ]

        radius = stroke.radius

        # 连接相邻坐标点
        for start, end in zip(
            points[:-1],
            points[1:]
        ):
            cv2.line(
                mask,
                start,
                end,
                color=label,
                thickness=radius * 2,
                lineType=cv2.LINE_8
            )

        # 填充圆形笔刷
        for point in points:

            cv2.circle(
                mask,
                center=point,
                radius=radius,
                color=label,
                thickness=-1,
                lineType=cv2.LINE_8
            )

    @staticmethod
    def apply_strokes(
        mask: np.ndarray,
        strokes: list[Stroke]
    ) -> np.ndarray:

        updated_mask = mask.copy()

        # 按照用户实际绘制顺序更新
        for stroke in strokes:

            MaskManager.apply_stroke(
                updated_mask,
                stroke
            )

        return updated_mask
