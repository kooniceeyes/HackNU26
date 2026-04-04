"""
database/repositories.py - Реализация Repository Pattern
Обеспечивает абстракцию над базой данных SQLAlchemy
"""
from typing import List, Optional, Type, TypeVar, Any, Dict
from datetime import datetime, timedelta
from sqlalchemy import select, update, delete, func, desc, and_
from sqlalchemy.ext.asyncio import AsyncSession

from core import (
    IRepository, ILocomotiveRepository, ITelemetryRepository, 
    IAlertRepository, LocomotiveInfo, LocomotiveTelemetry, 
    AlertResponse, LocomotiveStatus, AlertSeverity, AlertType,
    UserBase, UserRole
)
from .models import (
    Base, Locomotive, Telemetry, AIResult, Event, User
)

ModelType = TypeVar("ModelType", bound=Base)


class BaseRepository(IRepository):
    """Базовый репозиторий с базовыми CRUD операциями SQLAlchemy"""
    def __init__(self, session: AsyncSession, model: Type[ModelType]):
        self.session = session
        self.model = model

    async def add(self, item_schema: Any) -> str:
        """Добавить новую запись. Принимает Pydantic модель или dict"""
        obj_data = item_schema.model_dump() if hasattr(item_schema, "model_dump") else item_schema
        db_obj = self.model(**obj_data)
        self.session.add(db_obj)
        await self.session.commit()
        await self.session.refresh(db_obj)
        return str(db_obj.id)

    async def get(self, item_id: str) -> Optional[ModelType]:
        query = select(self.model).filter_by(id=item_id)
        result = await self.session.execute(query)
        return result.scalars().first()

    async def list(self, skip: int = 0, limit: int = 100) -> List[ModelType]:
        query = select(self.model).offset(skip).limit(limit)
        result = await self.session.execute(query)
        return list(result.scalars().all())

    async def update(self, item_id: str, data: Dict[str, Any]) -> Optional[ModelType]:
        if not data:
            return await self.get(item_id)
            
        stmt = (
            update(self.model)
            .where(self.model.id == item_id)
            .values(**data, updated_at=datetime.utcnow() if hasattr(self.model, 'updated_at') else None)
        )
        await self.session.execute(stmt)
        await self.session.commit()
        return await self.get(item_id)

    async def delete(self, item_id: str) -> bool:
        stmt = delete(self.model).where(self.model.id == item_id)
        result = await self.session.execute(stmt)
        await self.session.commit()
        return result.rowcount > 0


class LocomotiveRepository(BaseRepository, ILocomotiveRepository):
    """Репозиторий для локомотивов"""
    def __init__(self, session: AsyncSession):
        super().__init__(session, Locomotive)
        
    def _to_schema(self, db_obj: Locomotive) -> LocomotiveInfo:
        return LocomotiveInfo.model_validate(db_obj)

    async def get_by_number(self, number: str) -> Optional[LocomotiveInfo]:
        query = select(self.model).filter_by(number=number)
        result = await self.session.execute(query)
        db_obj = result.scalars().first()
        return self._to_schema(db_obj) if db_obj else None

    async def get_by_driver(self, driver_id: str) -> List[LocomotiveInfo]:
        query = select(self.model).filter_by(driver_id=driver_id)
        result = await self.session.execute(query)
        return [self._to_schema(obj) for obj in result.scalars().all()]

    async def get_active_locomotives(self) -> List[LocomotiveInfo]:
        """Получить локомотивы, которые находятся в движении или на маршруте"""
        query = select(self.model).filter(self.model.status == LocomotiveStatus.RUNNING.value)
        result = await self.session.execute(query)
        return [self._to_schema(obj) for obj in result.scalars().all()]
        
    async def get_by_dispatcher(self, dispatcher_id: str) -> List[LocomotiveInfo]:
         query = select(self.model).filter_by(dispatcher_id=dispatcher_id)
         result = await self.session.execute(query)
         return [self._to_schema(obj) for obj in result.scalars().all()]


class TelemetryRepository(BaseRepository, ITelemetryRepository):
    """Репозиторий для времени-рядов телеметрии (append-only по большей части)"""
    def __init__(self, session: AsyncSession):
        super().__init__(session, Telemetry)

    def _to_schema(self, db_obj: Telemetry) -> LocomotiveTelemetry:
        return LocomotiveTelemetry.model_validate(db_obj)

    async def add(self, telemetry: LocomotiveTelemetry) -> str:
        """Оптимизированное добавление без refresh для таймсерий"""
        print(f"Adding telemetry for {telemetry.locomotive_id}")
        db_obj = self.model(**telemetry.model_dump())
        self.session.add(db_obj)
        await self.session.commit()
        print(f"Committed telemetry id {db_obj.id}")
        return str(db_obj.id)
        
    async def add_batch(self, telemetries: List[LocomotiveTelemetry]) -> int:
        """Батч инсерт для высокой производительности (важно для IoT)"""
        db_objs = [self.model(**t.model_dump()) for t in telemetries]
        self.session.add_all(db_objs)
        await self.session.commit()
        return len(db_objs)

    async def get_latest(self, locomotive_id: str) -> Optional[LocomotiveTelemetry]:
        query = (
            select(self.model)
            .filter_by(locomotive_id=locomotive_id)
            .order_by(desc(self.model.timestamp))
            .limit(1)
        )
        result = await self.session.execute(query)
        db_obj = result.scalars().first()
        print(f"get_latest for {locomotive_id}: {db_obj}")
        return self._to_schema(db_obj) if db_obj else None

    async def get_history(self, locomotive_id: str, hours: int = 24) -> List[LocomotiveTelemetry]:
        since = datetime.utcnow() - timedelta(hours=hours)
        query = (
            select(self.model)
            .filter(
                and_(
                    self.model.locomotive_id == locomotive_id,
                    self.model.timestamp >= since
                )
            )
            .order_by(self.model.timestamp)
        )
        result = await self.session.execute(query)
        return [self._to_schema(obj) for obj in result.scalars().all()]


class AlertRepository(BaseRepository, IAlertRepository):
    """Репозиторий для уведомлений (Алертов)"""
    def __init__(self, session: AsyncSession):
        super().__init__(session, Event)
        
    def _to_schema(self, db_obj: Event) -> AlertResponse:
         alert_type = (
             AlertType(db_obj.type)
             if db_obj.type
             else AlertType.ANOMALY_DETECTED
         )
         severity = (
             AlertSeverity(db_obj.severity)
             if db_obj.severity
             else AlertSeverity.WARNING
         )

         return AlertResponse(
             id=str(db_obj.id),
             locomotive_id=db_obj.locomotive_id,
             type=alert_type,
             severity=severity,
             message=db_obj.message or "",
             metadata=db_obj.metadata_json,
             is_acknowledged=db_obj.is_acknowledged,
             acknowledged_by=db_obj.acknowledged_by,
             acknowledged_at=db_obj.acknowledged_at,
             created_at=db_obj.created_at,
             resolved_at=db_obj.resolved_at,
         )

    async def add(self, alert: Any) -> str:
        """Добавить новый алерт с учетом поля metadata"""
        obj_data = alert.model_dump(mode="json") if hasattr(alert, "model_dump") else alert
        if "metadata" in obj_data and "metadata_json" not in obj_data:
            obj_data["metadata_json"] = obj_data.pop("metadata")
        db_obj = self.model(**obj_data)
        self.session.add(db_obj)
        await self.session.commit()
        await self.session.refresh(db_obj)
        return str(db_obj.id)

    async def get_active_alerts(self, locomotive_id: Optional[str] = None) -> List[AlertResponse]:
        """Получить не закрытые алерты (можно фильтром по локомотиву)"""
        query = select(self.model).filter(
            self.model.is_acknowledged.is_(False),
            self.model.resolved_at.is_(None)
        )
        if locomotive_id:
            query = query.filter_by(locomotive_id=locomotive_id)
            
        # Сначала критичные
        query = query.order_by(
            func.case(
                (self.model.severity == AlertSeverity.CRITICAL.value, 1),
                (self.model.severity == AlertSeverity.ERROR.value, 2),
                (self.model.severity == AlertSeverity.WARNING.value, 3),
                else_=4
            ).asc(),
            desc(self.model.created_at)
        )
        result = await self.session.execute(query)
        return [self._to_schema(obj) for obj in result.scalars().all()]

    async def acknowledge_alert(self, alert_id: str, user_id: str) -> Optional[AlertResponse]:
        """Отметить алерт как прочитанный (взятый в работу) диспетчером/машинистом"""
        now = datetime.utcnow()
        stmt = (
            update(self.model)
            .where(self.model.id == alert_id)
            .values(
                is_acknowledged=True, 
                acknowledged_by=user_id,
                acknowledged_at=now
            )
        )
        await self.session.execute(stmt)
        await self.session.commit()
        
        # Возвращаем обновленный
        db_obj = await self.get(alert_id)
        return self._to_schema(db_obj) if db_obj else None
        
    async def resolve_alert(self, alert_id: str) -> bool:
         """Закрыть алерт (проблема решена)"""
         stmt = (
             update(self.model)
             .where(self.model.id == alert_id)
             .values(resolved_at=datetime.utcnow())
         )
         result = await self.session.execute(stmt)
         await self.session.commit()
         return result.rowcount > 0


class UserRepository(BaseRepository):
     """CRUD для пользователей"""
     def __init__(self, session: AsyncSession):
        super().__init__(session, User)
        
     async def get_by_username(self, username: str) -> Optional[User]:
         query = select(self.model).filter_by(username=username)
         result = await self.session.execute(query)
         return result.scalars().first()
