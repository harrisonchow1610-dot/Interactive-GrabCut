import cv2
import numpy as np


class ImageProcessor:

    @staticmethod
    def extract_foreground(
        image: np.ndarray,
        binary_mask: np.ndarray
    ) -> np.ndarray:

        # BGR 转 BGRA
        result = cv2.cvtColor(
            image,
            cv2.COLOR_BGR2BGRA
        )

        # 设置 Alpha 透明度通道
        result[:, :, 3] = binary_mask

        # 将背景区域的颜色值清零
        result[binary_mask == 0, :3] = 0

        return result
