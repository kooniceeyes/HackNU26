from pydantic import BaseModel, Field
from datetime import datetime
from typing import List

class TelemetryIn(BaseModel):
    locomotive_id: str
    timestamp: datetime
    speed_kph: float = Field(ge=0, le=250)
    traction_current_a: float = Field(ge=0, le=2000)
    motor_temperature_c: float = Field(ge=-40, le=600)
    vibration_level: float = Field(ge=0, le=5)
    wheel_slip_ratio: float = Field(ge=0, le=1)
    gradient_permille: float = Field(ge=-60, le=60)
    state: str = "RUN"

class HealthAnalysis(BaseModel):
    locomotive_id: str
    timestamp: datetime
    health_index: float = Field(ge=0, le=100)
    temperature_penalty: float = Field(ge=0)
    vibration_penalty: float = Field(ge=0)
    slip_penalty: float = Field(ge=0)
    alerts: List[str] = Field(default_factory=list)
