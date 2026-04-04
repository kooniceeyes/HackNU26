"""
core/models.py - Базовые модели данных (Pydantic)
"""
from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field, ConfigDict

from .enums import (
    LocomotiveStatus, LocomotiveType, UserRole, 
    AlertSeverity, AlertType, DataQuality
)


# ============== LOCOMOTIVE MODELS ==============

class LocomotiveTelemetry(BaseModel):
    """Телеметрические данные локомотива в real-time"""
    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "locomotive_id": "LOC-001",
                "speed": 80.5,
                "engine_temperature": 82.3,
                "oil_pressure": 4.5,
                "fuel_level": 75.0,
                "brake_pressure": 5.1,
                "latitude": 43.2450,
                "longitude": 76.9402,
                "timestamp": "2026-04-04T10:30:00"
            }
        }
    )
    
    locomotive_id: str = Field(..., description="ID локомотива")
    speed: float = Field(..., ge=0, le=250, description="Скорость км/ч")
    engine_temperature: float = Field(..., description="Температура двигателя °C")
    oil_pressure: float = Field(..., ge=0, description="Давление масла бар")
    fuel_level: float = Field(..., ge=0, le=100, description="Уровень топлива %")
    brake_pressure: float = Field(..., ge=0, description="Давление тормоза бар")
    wheel_rpm: List[float] = Field(default_factory=list, description="RPM по осям")
    latitude: Optional[float] = Field(None, description="Географическая широта")
    longitude: Optional[float] = Field(None, description="Географическая долгота")
    kilometer_mark: Optional[float] = Field(None, description="Километраж пути")
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    data_quality: DataQuality = DataQuality.GOOD


class LocomotiveInfo(BaseModel):
    """Информация о локомотиве"""
    model_config = ConfigDict(from_attributes=True)
    
    id: str = Field(..., description="Уникальный ID локомотива")
    number: str = Field(..., description="Номер локомотива")
    type: LocomotiveType = Field(..., description="Тип локомотива")
    status: LocomotiveStatus = Field(default=LocomotiveStatus.IDLE)
    
    driver_id: Optional[str] = Field(None, description="ID машиниста")
    dispatcher_id: Optional[str] = Field(None, description="ID диспетчера")
    
    route: Optional[str] = Field(None, description="Маршрут следования")
    destination: Optional[str] = Field(None, description="Конечная станция")
    
    max_speed: float = Field(default=200, description="Максимальная скорость")
    last_maintenance: Optional[datetime] = Field(None)
    next_maintenance: Optional[datetime] = Field(None)
    
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)


# ============== USER MODELS ==============

class UserBase(BaseModel):
    """Базовая информация о пользователе"""
    username: str = Field(..., min_length=3, max_length=50)
    email: str = Field(..., pattern=r"^[\da-z._-]+@[\da-z.-]+\.[a-z]{2,}$")
    full_name: Optional[str] = Field(None)
    role: UserRole = Field(...)
    
    
class UserCreate(UserBase):
    """Данные для создания пользователя"""
    password: str = Field(..., min_length=8)


class UserResponse(UserBase):
    """Ответ с данными пользователя"""
    model_config = ConfigDict(from_attributes=True)
    
    id: str
    is_active: bool = True
    created_at: datetime


class UserLogin(BaseModel):
    """Данные для входа"""
    username: str
    password: str


class TokenResponse(BaseModel):
    """Ответ с JWT токеном"""
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


# ============== ALERT MODELS ==============

class AlertBase(BaseModel):
    """Базовая информация об алерте"""
    locomotive_id: str
    type: AlertType
    severity: AlertSeverity
    message: str
    
    
class AlertCreate(AlertBase):
    """Данные для создания алерта"""
    metadata: Optional[Dict[str, Any]] = None


class AlertResponse(AlertBase):
    """Ответ с информацией об алерте"""
    model_config = ConfigDict(from_attributes=True)
    
    id: str
    metadata: Optional[Dict[str, Any]] = None
    is_acknowledged: bool = False
    acknowledged_by: Optional[str] = None
    acknowledged_at: Optional[datetime] = None
    created_at: datetime
    resolved_at: Optional[datetime] = None


# ============== ANALYTICS MODELS ==============

class AnomalyDetection(BaseModel):
    """Результат анализа на аномалии"""
    locomotive_id: str
    is_anomaly: bool = False
    anomaly_score: float = Field(..., ge=0.0, le=1.0)
    anomaly_type: Optional[str] = Field(None)
    affected_parameters: List[str] = Field(default_factory=list)
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    recommendations: List[str] = Field(default_factory=list)
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class PerformanceMetrics(BaseModel):
    """Метрики производительности локомотива"""
    locomotive_id: str
    average_speed: float
    max_speed_reached: float
    fuel_efficiency: float
    maintenance_health_score: float = Field(..., ge=0, le=100)
    uptime_percentage: float = Field(..., ge=0, le=100)
    anomalies_count: int = 0
    period_from: datetime
    period_to: datetime


# ============== ANALYTICS RESULTS ==============

class AIAnalysisResult(BaseModel):
    """Результат анализа от AI модуля"""
    locomotive_id: str
    analysis_type: str  # "anomaly", "prediction", "health_check"
    result: Dict[str, Any]
    confidence_score: float = Field(..., ge=0.0, le=1.0)
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    model_version: str = "1.0"


# ============== DASHBOARD MODELS ==============

class DashboardState(BaseModel):
    """Состояние дашборда для фронтенда"""
    locomotives: List[LocomotiveInfo]
    active_alerts: List[AlertResponse]
    system_health: float = Field(..., ge=0, le=100)
    connected_drivers: int
    last_update: datetime = Field(default_factory=datetime.utcnow)


class WebSocketMessage(BaseModel):
    """Сообщение через WebSocket"""
    type: str  # "telemetry", "alert", "update", "command"
    data: Dict[str, Any]
    timestamp: datetime = Field(default_factory=datetime.utcnow)


# ============== SYSTEM CONFIG ==============

class SystemConfig(BaseModel):
    """Конфигурация системы"""
    max_locomotives: int = 100
    alert_check_interval_seconds: int = 5
    telemetry_batch_size: int = 50
    ai_analysis_interval_seconds: int = 30
    websocket_heartbeat_interval: int = 30
    enable_email_notifications: bool = True
    enable_sms_notifications: bool = False
    log_level: str = "INFO"
