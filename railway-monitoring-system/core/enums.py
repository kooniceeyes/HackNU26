"""
core/enums.py - Перечисления для системы
"""
from enum import Enum


class LocomotiveStatus(str, Enum):
    """Статусы локомотива"""
    IDLE = "idle"           # Простой
    RUNNING = "running"     # В движении
    MAINTENANCE = "maintenance"  # На техническом обслуживании
    FAULT = "fault"         # Неисправность
    EMERGENCY_STOP = "emergency_stop"  # Экстренная остановка


class LocomotiveType(str, Enum):
    """Типы локомотивов"""
    DIESEL = "diesel"
    ELECTRIC = "electric"
    FREIGHT = "freight"
    PASSENGER = "passenger"


class UserRole(str, Enum):
    """Роли пользователей"""
    MACHINE_DRIVER = "machine_driver"  # Машинист
    DISPATCHER = "dispatcher"           # Диспетчер
    ADMIN = "admin"                     # Администратор
    ANALYST = "analyst"                 # Аналитик


class AlertSeverity(str, Enum):
    """Уровни серьёзности алертов"""
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class AlertType(str, Enum):
    """Типы алертов"""
    OVERSPEED = "overspeed"
    FUEL_LOW = "fuel_low"
    TEMPERATURE_HIGH = "temperature_high"
    OIL_PRESSURE_LOW = "oil_pressure_low"
    BRAKE_FAILURE = "brake_failure"
    ANOMALY_DETECTED = "anomaly_detected"
    SCHEDULE_DEVIATION = "schedule_deviation"
    MAINTENANCE_DUE = "maintenance_due"
    AI_HEALTH_DROP = "ai_health_drop"


class NotificationChannel(str, Enum):
    """Каналы отправки уведомлений"""
    WEBSOCKET = "websocket"
    EMAIL = "email"
    SMS = "sms"
    PUSH = "push"
    IN_APP = "in_app"


class DataQuality(str, Enum):
    """Качество данных"""
    EXCELLENT = "excellent"
    GOOD = "good"
    WARNING = "warning"
    POOR = "poor"
    NO_DATA = "no_data"
