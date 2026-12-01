"""REST API 请求模型。"""

from pydantic import BaseModel, Field, field_validator


class OrderCreate(BaseModel):
    """创建订单请求。"""

    pickup_code: str = Field(pattern=r"^P\d+$")
    dropoff_code: str = Field(pattern=r"^D\d+$")
    priority: int = Field(ge=1, le=5)


class SpeedUpdate(BaseModel):
    """修改仿真倍速请求。"""

    speed: float

    @field_validator("speed")
    @classmethod
    def validate_speed(cls, speed: float) -> float:
        """只接受预设倍速。"""

        if speed not in {0.5, 1.0, 2.0, 4.0}:
            raise ValueError("倍速只允许 0.5、1、2 或 4")
        return speed
