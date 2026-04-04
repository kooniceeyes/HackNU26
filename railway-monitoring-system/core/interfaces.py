"""
core/interfaces.py - Абстрактные интерфейсы для расширяемости
"""
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional, Callable
from .models import (
    LocomotiveTelemetry, AnomalyDetection, AlertResponse,
    AIAnalysisResult, LocomotiveInfo
)


# ============== DATA SOURCE INTERFACE ==============

class IDataSource(ABC):
    """Интерфейс для любого источника данных"""
    
    @abstractmethod
    async def connect(self) -> None:
        """Подключиться к источнику данных"""
        pass
    
    @abstractmethod
    async def disconnect(self) -> None:
        """Отключиться от источника"""
        pass
    
    @abstractmethod
    async def get_telemetry(self, locomotive_id: str) -> Optional[LocomotiveTelemetry]:
        """Получить телеметрию"""
        pass
    
    @abstractmethod
    async def is_connected(self) -> bool:
        """Проверить соединение"""
        pass


# ============== DATABASE REPOSITORY INTERFACE ==============

class IRepository(ABC):
    """Базовый интерфейс репозитория (работа с БД)"""
    
    @abstractmethod
    async def add(self, item: Any) -> str:
        """Добавить объект. Возвращает ID"""
        pass
    
    @abstractmethod
    async def get(self, item_id: str) -> Optional[Any]:
        """Получить объект по ID"""
        pass
    
    @abstractmethod
    async def list(self, skip: int = 0, limit: int = 100) -> List[Any]:
        """Получить список объектов с пагинацией"""
        pass
    
    @abstractmethod
    async def update(self, item_id: str, data: Dict[str, Any]) -> Optional[Any]:
        """Обновить объект"""
        pass
    
    @abstractmethod
    async def delete(self, item_id: str) -> bool:
        """Удалить объект"""
        pass


class ILocomotiveRepository(IRepository):
    """Репозиторий локомотивов"""
    
    @abstractmethod
    async def get_by_number(self, number: str) -> Optional[LocomotiveInfo]:
        """Получить локомотив по номеру"""
        pass
    
    @abstractmethod
    async def get_by_driver(self, driver_id: str) -> List[LocomotiveInfo]:
        """Получить локомотивы водителя"""
        pass
    
    @abstractmethod
    async def get_active_locomotives(self) -> List[LocomotiveInfo]:
        """Получить активные локомотивы"""
        pass


class ITelemetryRepository(IRepository):
    """Репозиторий телеметрии"""
    
    @abstractmethod
    async def get_latest(self, locomotive_id: str) -> Optional[LocomotiveTelemetry]:
        """Получить последние данные"""
        pass
    
    @abstractmethod
    async def get_history(
        self, 
        locomotive_id: str, 
        hours: int = 24
    ) -> List[LocomotiveTelemetry]:
        """Получить историю за N часов"""
        pass


class IAlertRepository(IRepository):
    """Репозиторий алертов"""
    
    @abstractmethod
    async def get_active_alerts(self, locomotive_id: Optional[str] = None) -> List[AlertResponse]:
        """Получить активные алерты"""
        pass
    
    @abstractmethod
    async def acknowledge_alert(
        self, 
        alert_id: str, 
        user_id: str
    ) -> Optional[AlertResponse]:
        """Подтвердить получение алерта"""
        pass

    @abstractmethod
    async def resolve_alert(self, alert_id: str) -> bool:
        """Закрыть алерт (проблема решена)"""
        pass


# ============== AI PROCESSOR INTERFACE ==============

class IAIProcessor(ABC):
    """Интерфейс для AI модулей анализа"""
    
    @abstractmethod
    async def analyze(self, telemetry: LocomotiveTelemetry) -> AIAnalysisResult:
        """Анализировать телеметрию"""
        pass
    
    @abstractmethod
    async def is_ready(self) -> bool:
        """Проверить готовность AI модуля"""
        pass
    
    @abstractmethod
    def get_model_version(self) -> str:
        """Получить версию модели"""
        pass


class IAnomalyDetector(IAIProcessor):
    """Интерфейс для детектора аномалий"""
    
    @abstractmethod
    async def detect_anomaly(
        self, 
        telemetry: LocomotiveTelemetry
    ) -> AnomalyDetection:
        """Обнаружить аномалию"""
        pass
    
    @abstractmethod
    async def train(self, training_data: List[LocomotiveTelemetry]) -> None:
        """Переобучить модель на новых данных"""
        pass


# ============== ALERT MANAGER INTERFACE ==============

class IAlertManager(ABC):
    """Интерфейс для управления алертами"""
    
    @abstractmethod
    async def create_alert(
        self,
        locomotive_id: str,
        alert_type: str,
        severity: str,
        message: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> AlertResponse:
        """Создать алерт"""
        pass
    
    @abstractmethod
    async def get_active_alerts(self) -> List[AlertResponse]:
        """Получить все активные алерты"""
        pass
    
    @abstractmethod
    async def acknowledge_alert(
        self,
        alert_id: str,
        user_id: str
    ) -> Optional[AlertResponse]:
        """Подтвердить алерт"""
        pass


# ============== NOTIFICATION HANDLER INTERFACE ==============

class INotificationHandler(ABC):
    """Интерфейс для обработчика уведомлений"""
    
    @abstractmethod
    async def send(
        self,
        recipient: str,
        subject: str,
        message: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> bool:
        """Отправить уведомление. Возвращает успех"""
        pass
    
    @abstractmethod
    async def is_available(self) -> bool:
        """Проверить доступность канала"""
        pass


# ============== EVENT BUS INTERFACE ==============

class IEventBus(ABC):
    """Интерфейс для Event Bus (pub/sub)"""
    
    @abstractmethod
    async def publish(self, event_type: str, data: Dict[str, Any]) -> None:
        """Опубликовать событие"""
        pass
    
    @abstractmethod
    async def subscribe(
        self,
        event_type: str,
        handler: Callable[[str, Dict[str, Any]], Any]
    ) -> str:
        """Подписаться на событие. Возвращает subscription_id"""
        pass
    
    @abstractmethod
    async def unsubscribe(self, subscription_id: str) -> bool:
        """Отписаться от события"""
        pass


# ============== SERVICE BUS INTERFACE ==============

class IService(ABC):
    """Базовый интерфейс сервиса"""
    
    @abstractmethod
    async def initialize(self) -> None:
        """Инициализировать сервис"""
        pass
    
    @abstractmethod
    async def shutdown(self) -> None:
        """Выключить сервис"""
        pass
    
    @abstractmethod
    async def health_check(self) -> bool:
        """Проверить здоровье сервиса"""
        pass


# ============== PIPELINE INTERFACE ==============

class IDataPipeline(IService):
    """Интерфейс для data pipeline (source -> db -> ai -> output)"""
    
    @abstractmethod
    async def process(self) -> None:
        """Запустить обработку данных"""
        pass
    
    @abstractmethod
    async def add_processor(self, processor: Callable[..., Any]) -> None:
        """Добавить процессор в pipeline"""
        pass


# ============== AUTHENTICATION INTERFACE ==============

class IAuthService(IService):
    """Интерфейс для сервиса аутентификации"""
    
    @abstractmethod
    async def authenticate(
        self,
        username: str,
        password: str
    ) -> Optional[str]:
        """Аутентифицировать пользователя. Возвращает JWT token"""
        pass
    
    @abstractmethod
    async def verify_token(self, token: str) -> Optional[Dict[str, Any]]:
        """Проверить токен. Возвращает payload"""
        pass
    
    @abstractmethod
    async def has_permission(
        self,
        user_id: str,
        permission: str
    ) -> bool:
        """Проверить разрешение пользователя"""
        pass
