from io import BytesIO

import cv2
import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError

from app.config import settings


SUPPORTED_FORMATS = {"JPEG", "PNG", "WEBP"}


class ImageValidationError(Exception):

    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.status_code = status_code


def decode_image(
    content: bytes
) -> tuple[np.ndarray, str]:

    if not content:
        raise ImageValidationError("图片文件为空")

    if len(content) > settings.MAX_UPLOAD_SIZE:
        raise ImageValidationError(
            "图片文件超过大小限制",
            status_code=413
        )

    try:
        with Image.open(BytesIO(content)) as source:

            image_format = source.format

            if image_format not in SUPPORTED_FORMATS:
                raise ImageValidationError(
                    "不支持的图片格式",
                    status_code=415
                )

            width, height = source.size

            if width * height > settings.MAX_IMAGE_PIXELS:
                raise ImageValidationError(
                    "图片分辨率超过限制",
                    status_code=413
                )

            # 根据 EXIF 信息修正图像方向
            source = ImageOps.exif_transpose(source)

            # 统一转换为 RGB
            rgb_image = source.convert("RGB")

            image_array = np.array(rgb_image)

            # RGB 转换为 OpenCV BGR
            bgr_image = cv2.cvtColor(
                image_array,
                cv2.COLOR_RGB2BGR
            )

            return bgr_image, image_format

    except ImageValidationError:
        raise

    except (
        UnidentifiedImageError,
        Image.DecompressionBombError,
        OSError,
        ValueError
    ) as exc:
        raise ImageValidationError(
            "无法读取图片，文件可能已损坏"
        ) from exc


def encode_png(image: np.ndarray) -> bytes:

    success, buffer = cv2.imencode(".png", image)

    if not success:
        raise RuntimeError("PNG 图像编码失败")

    return buffer.tobytes()
