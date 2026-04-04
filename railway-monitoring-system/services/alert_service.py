"""
services/alert_service.py - Business logic for alerts.
"""
from typing import List, Dict, Any, Optional
import logging

from core import (
    IAlertManager, IAlertRepository, IEventBus, AlertResponse,
    AlertType, AlertSeverity
)

logger = logging.getLogger(__name__)


def _normalize_enum(value, enum_cls):
    if isinstance(value, enum_cls):
        return value
    return enum_cls(value)


class AlertService(IAlertManager):
    """
    Manages alerts:
    - persists to DB
    - publishes notifications via EventBus
    - acknowledges/resolves
    """

    def __init__(
        self,
        alert_repository: IAlertRepository,
        event_bus: IEventBus,
    ):
        self.repo = alert_repository
        self.event_bus = event_bus

    async def create_alert(
        self,
        locomotive_id: str,
        alert_type: str,
        severity: str,
        message: str,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> AlertResponse:
        from core import AlertCreate

        alert_type_enum = _normalize_enum(alert_type, AlertType)
        severity_enum = _normalize_enum(severity, AlertSeverity)

        alert_create = AlertCreate(
            locomotive_id=locomotive_id,
            type=alert_type_enum,
            severity=severity_enum,
            message=message,
            metadata=metadata,
        )

        alert_id = await self.repo.add(alert_create)
        new_alert = await self.repo.get(alert_id)
        if not new_alert:
            raise Exception("Db failed to persist Alert.")

        alert_obj = (
            new_alert
            if isinstance(new_alert, AlertResponse)
            else AlertResponse.model_validate(new_alert)
        )
        payload = alert_obj.model_dump(mode="json")
        await self.event_bus.publish("alert_created", payload)

        return alert_obj

    async def get_active_alerts(self) -> List[AlertResponse]:
        return await self.repo.get_active_alerts()

    async def acknowledge_alert(
        self,
        alert_id: str,
        user_id: str,
    ) -> Optional[AlertResponse]:
        updated_alert = await self.repo.acknowledge_alert(alert_id, user_id)

        if updated_alert:
            alert_obj = (
                updated_alert
                if isinstance(updated_alert, AlertResponse)
                else AlertResponse.model_validate(updated_alert)
            )
            payload = alert_obj.model_dump(mode="json")
            await self.event_bus.publish("alert_acknowledged", payload)

        return updated_alert

    async def resolve_alert(self, alert_id: str) -> bool:
        success = await self.repo.resolve_alert(alert_id)
        if success:
            await self.event_bus.publish("alert_resolved", {"alert_id": alert_id})
        return success
