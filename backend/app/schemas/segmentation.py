from typing import Literal
from pydantic import BaseModel, Field
from app.config import settings

class Rectangle(BaseModel):
    x: int = Field(ge=0)
    y: int = Field(ge=0)
    width: int = Field(gt=0)
    height: int = Field(gt=0)

class Point(BaseModel):
    x: int = Field(ge=0)
    y: int = Field(ge=0)

class Stroke(BaseModel):
    id: str
    type: Literal["foreground", "background"]
    radius: int = Field(default=15, ge=1, le=200)
    points: list[Point] = Field(min_length=1, max_length=10000)

class IterationOptions(BaseModel):
    iterations: int = Field(default=settings.DEFAULT_ITERATIONS, ge=1, le=settings.MAX_ITERATIONS)
    adaptive: bool = False
    convergence_threshold: float = Field(default=0.5, ge=0.0, le=100.0)
    stable_iterations: int = Field(default=2, ge=1, le=10)

class InitializeRequest(IterationOptions):
    rectangle: Rectangle

class RefineRequest(InitializeRequest):
    strokes: list[Stroke] = Field(default_factory=list, max_length=300)

class IterationMetric(BaseModel):
    iteration: int
    mask_change_rate: float
    foreground_ratio: float
    processing_time_ms: float
    total_time_ms: float
    mask_url: str

class SegmentationResult(BaseModel):
    session_id: str
    status: str
    mask_version: int
    iterations: int
    processing_time_ms: float
    foreground_ratio: float
    mask_url: str
    result_url: str
    iteration_history: list[IterationMetric] = Field(default_factory=list)
    stop_reason: str = ""
    adaptive: bool = False

class SegmentationResponse(BaseModel):
    success: bool = True
    data: SegmentationResult
