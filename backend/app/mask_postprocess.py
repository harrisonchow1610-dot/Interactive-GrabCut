"""Stateless postprocessing of an existing binary GrabCut mask."""
import base64
import struct
from time import perf_counter

import cv2
import numpy as np
from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from starlette.concurrency import run_in_threadpool

router = APIRouter(tags=['mask postprocessing'])
MAX_PIXELS = 20_000_000
MAX_PNG_BYTES = 96 * 1024 * 1024


def decode_png(data: bytes, flags: int) -> np.ndarray:
    if len(data) < 33 or data[:8] != b'\x89PNG\r\n\x1a\n' or data[12:16] != b'IHDR':
        raise ValueError('请输入 PNG 图像')
    width, height = struct.unpack('>II', data[16:24])
    if not width or not height or width * height > MAX_PIXELS:
        raise ValueError('图像尺寸超过限制（2000 万像素）')
    image = cv2.imdecode(np.frombuffer(data, dtype=np.uint8), flags)
    if image is None or image.shape[:2] != (height, width):
        raise ValueError('PNG 解码失败')
    return image


def remove_small(mask: np.ndarray, area: int) -> np.ndarray:
    n, labels, stats, _ = cv2.connectedComponentsWithStats(mask, connectivity=8)
    keep = stats[:, cv2.CC_STAT_AREA] >= area
    keep[0] = False
    return (keep[labels].astype(np.uint8) * 255)


def fill_holes(mask: np.ndarray, area: int) -> np.ndarray:
    n, labels, stats, _ = cv2.connectedComponentsWithStats(cv2.bitwise_not(mask), connectivity=4)
    fill = stats[:, cv2.CC_STAT_AREA] <= area
    fill[0] = False
    # Any component touching an image boundary is exterior background.
    fill[labels[0, :]] = False
    fill[labels[-1, :]] = False
    fill[labels[:, 0]] = False
    fill[labels[:, -1]] = False
    output = mask.copy()
    output[fill[labels]] = 255
    return output


def kernel(radius: int) -> np.ndarray:
    return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * radius + 1, 2 * radius + 1))


def optimize_mask(raw: np.ndarray, min_area: int = 0, max_hole: int = 0,
                  smooth: int = 0, shift: int = 0, feather: int = 0):
    if raw.ndim != 2 or raw.dtype != np.uint8:
        raise ValueError('蒙版必须为 uint8 单通道图像')
    if not (0 <= min_area <= 10000 and 0 <= max_hole <= 10000 and
            0 <= smooth <= 12 and -20 <= shift <= 20 and 0 <= feather <= 20):
        raise ValueError('后处理参数超出范围')
    mask = np.where(raw >= 128, 255, 0).astype(np.uint8)
    if min_area:
        mask = remove_small(mask, min_area)
    if max_hole:
        mask = fill_holes(mask, max_hole)
    if smooth:
        k = kernel(smooth)
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, k)
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, k)
    if shift:
        operation = cv2.dilate if shift > 0 else cv2.erode
        mask = operation(mask, kernel(abs(shift)), borderType=cv2.BORDER_CONSTANT, borderValue=0)
    if not feather or not mask.any():
        return mask, mask.copy()
    # Signed distance. Padding with background defines the image boundary.
    padded = cv2.copyMakeBorder(mask, 1, 1, 1, 1, cv2.BORDER_CONSTANT, value=0)
    inside = cv2.distanceTransform(padded, cv2.DIST_L2, cv2.DIST_MASK_PRECISE)[1:-1, 1:-1]
    outside = cv2.distanceTransform(cv2.bitwise_not(padded), cv2.DIST_L2, cv2.DIST_MASK_PRECISE)[1:-1, 1:-1]
    alpha = np.rint(np.clip(0.5 + (inside - outside) / (2.0 * feather), 0, 1) * 255).astype(np.uint8)
    return mask, alpha


def encode(image: np.ndarray) -> str:
    success, buf = cv2.imencode('.png', image)
    if not success:
        raise ValueError('PNG 编码失败')
    return base64.b64encode(buf).decode('ascii')


def process(original_bytes, mask_bytes, min_area, max_hole, smooth, shift, feather):
    start = perf_counter()
    original = decode_png(original_bytes, cv2.IMREAD_COLOR)
    raw = decode_png(mask_bytes, cv2.IMREAD_GRAYSCALE)
    if original.shape[:2] != raw.shape:
        raise ValueError('原图与蒙版尺寸不一致')
    mask, alpha = optimize_mask(raw, min_area, max_hole, smooth, shift, feather)
    result = cv2.cvtColor(original, cv2.COLOR_BGR2BGRA)
    result[:, :, 3] = alpha
    ratio = float(np.count_nonzero(mask) / mask.size)
    raw_ratio = float(np.count_nonzero(raw >= 128) / raw.size)
    return {'mask_png': encode(mask), 'result_png': encode(result),
            'foreground_ratio': ratio, 'raw_foreground_ratio': raw_ratio,
            'changed_ratio': float(np.count_nonzero((raw >= 128) != (mask > 0)) / mask.size),
            'processing_time_ms': round((perf_counter() - start) * 1000, 2)}


@router.post('/mask-postprocess')
async def postprocess(original: UploadFile = File(...), mask: UploadFile = File(...),
                      min_area: int = Form(0, ge=0, le=10000),
                      max_hole: int = Form(0, ge=0, le=10000),
                      smooth: int = Form(0, ge=0, le=12),
                      shift: int = Form(0, ge=-20, le=20),
                      feather: int = Form(0, ge=0, le=20)):
    try:
        original_bytes = await original.read(MAX_PNG_BYTES + 1)
        mask_bytes = await mask.read(MAX_PNG_BYTES + 1)
        if max(len(original_bytes), len(mask_bytes)) > MAX_PNG_BYTES:
            raise HTTPException(413, 'PNG 文件超过 96 MB 限制')
        try:
            data = await run_in_threadpool(process, original_bytes, mask_bytes,
                                           min_area, max_hole, smooth, shift, feather)
        except (ValueError, cv2.error) as exc:
            raise HTTPException(400, str(exc)) from exc
        return {'success': True, 'data': data}
    finally:
        await original.close()
        await mask.close()
