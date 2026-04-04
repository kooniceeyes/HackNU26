"""
core/__init__.py
"""
from .enums import (
    LocomotiveStatus, LocomotiveType, UserRole, 
    AlertSeverity, AlertType, NotificationChannel, DataQuality
)
from .models import (
    LocomotiveTelemetry, LocomotiveInfo, UserBase, UserCreate,
    UserResponse, UserLogin, TokenResponse,
    AlertBase, AlertCreate, AlertResponse,
    AnomalyDetection, PerformanceMetrics, AIAnalysisResult,
    DashboardState, WebSocketMessage, SystemConfig
)
from .interfaces import (
    IDataSource, IRepository, ILocomotiveRepository, 
    ITelemetryRepository, IAlertRepository,
    IAIProcessor, IAnomalyDetector,
    IAlertManager, INotificationHandler, IEventBus,
    IService, IDataPipeline, IAuthService
)
from .exceptions import (
    RailwaySystemException, LocomotiveNotFoundException,
    TelemetryException, AIProcessorException, DatabaseException,
    AuthenticationException, PermissionDeniedException,
    DataSourceException, ConfigurationException, ServiceException,
    ValidationException
)

__all__ = [
    # Enums
    "LocomotiveStatus", "LocomotiveType", "UserRole",
    "AlertSeverity", "AlertType", "NotificationChannel", "DataQuality",
    # Models
    "LocomotiveTelemetry", "LocomotiveInfo",
    "UserBase", "UserCreate", "UserResponse", "UserLogin", "TokenResponse",
    "AlertBase", "AlertCreate", "AlertResponse",
    "AnomalyDetection", "PerformanceMetrics", "AIAnalysisResult",
    "DashboardState", "WebSocketMessage", "SystemConfig",
    # Interfaces
    "IDataSource", "IRepository", "ILocomotiveRepository",
    "ITelemetryRepository", "IAlertRepository",
    "IAIProcessor", "IAnomalyDetector",
    "IAlertManager", "INotificationHandler", "IEventBus",
    "IService", "IDataPipeline", "IAuthService",
    # Exceptions
    "RailwaySystemException", "LocomotiveNotFoundException",
    "TelemetryException", "AIProcessorException", "DatabaseException",
    "AuthenticationException", "PermissionDeniedException",
    "DataSourceException", "ConfigurationException", "ServiceException",
    "ValidationException"
]
