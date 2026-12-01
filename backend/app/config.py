from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # 系统基本信息
    APP_NAME: str = "Interactive GrabCut Studio"
    APP_VERSION: str = "1.0.0"
    API_PREFIX: str = "/api/v1"

    # 服务配置
    HOST: str = "127.0.0.1"
    PORT: int = 8000

    # 前端访问地址
    FRONTEND_ORIGINS: list[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ]

    # 图像上传限制
    MAX_UPLOAD_SIZE: int = 20 * 1024 * 1024
    MAX_IMAGE_PIXELS: int = 20_000_000

    # 任务管理配置
    SESSION_TTL: int = 7200
    MAX_SESSIONS: int = 5

    # GrabCut 默认参数
    DEFAULT_ITERATIONS: int = 5
    MAX_ITERATIONS: int = 20


settings = Settings()
