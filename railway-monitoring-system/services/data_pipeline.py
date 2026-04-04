"""
services/data_pipeline.py - Data orchestration pipeline.
"""
import asyncio
import contextlib
import logging
from typing import List, Callable, Any

from core import (
    IDataPipeline, IDataSource, ITelemetryRepository,
    IAnomalyDetector, IAlertManager, LocomotiveTelemetry,
    AlertSeverity, AlertType,
)

logger = logging.getLogger(__name__)


class DataPipelineService(IDataPipeline):
    """
    Orchestrates flow: data source -> DB -> AI -> alerts -> event bus.
    """

    def __init__(
        self,
        data_source: IDataSource,
        telemetry_repo: ITelemetryRepository,
        anomaly_detector: IAnomalyDetector,
        alert_manager: IAlertManager,
        event_bus: Any,
        locomotive_ids: List[str],
    ):
        self.data_source = data_source
        self.telemetry_repo = telemetry_repo
        self.ai = anomaly_detector
        self.alert_manager = alert_manager
        self.event_bus = event_bus
        self.loco_ids = locomotive_ids

        self.interval = 1.0
        self._is_running = False
        self._tasks: List[asyncio.Task] = []
        self._processors: List[Callable] = []

    async def initialize(self) -> None:
        if not await self.data_source.is_connected():
            await self.data_source.connect()

        if not await self.ai.is_ready():
            if hasattr(self.ai, "load_model"):
                await self.ai.load_model()  # type: ignore

        logger.info("Data Pipeline '%s' started.", self.__class__.__name__)
        self._is_running = True

    async def shutdown(self) -> None:
        self._is_running = False
        for task in self._tasks:
            task.cancel()
        if self._tasks:
            with contextlib.suppress(Exception):
                await asyncio.gather(*self._tasks, return_exceptions=True)
        await self.data_source.disconnect()
        logger.info("Pipeline stopped")

    async def health_check(self) -> bool:
        return (
            self._is_running
            and await self.data_source.is_connected()
            and await self.ai.is_ready()
        )

    async def process(self) -> None:
        try:
            while self._is_running:
                tasks = [self._process_locomotive(loco_id) for loco_id in self.loco_ids]
                await asyncio.gather(*tasks)
                await asyncio.sleep(self.interval)
        except asyncio.CancelledError:
            logger.info("Pipeline process loop cancelled.")
            raise

    async def _process_locomotive(self, loco_id: str) -> None:
        try:
            telemetry = await self.data_source.get_telemetry(loco_id)
            if not telemetry:
                return

            print(f"Adding telemetry for {loco_id}")
            await self.telemetry_repo.add(telemetry)

            if self.event_bus:
                await self.event_bus.publish(
                    "telemetry_update",
                    telemetry.model_dump(mode="json"),
                )

            from ai_processor.routes import ai_engine
            from ai_processor.schemas import TelemetryIn
            from database.connection import AsyncSessionLocal
            from database.infrastructure import DatabaseRepository
            from datetime import datetime

            ai_input = TelemetryIn(
                locomotive_id=loco_id,
                timestamp=datetime.utcnow(),
                speed_kph=telemetry.speed if hasattr(telemetry, "speed") else 0.0,
                traction_current_a=(
                    telemetry.oil_pressure * 100 if hasattr(telemetry, "oil_pressure") else 0.0
                ),
                motor_temperature_c=(
                    telemetry.engine_temperature if hasattr(telemetry, "engine_temperature") else 50.0
                ),
                vibration_level=(
                    0.4
                    if (hasattr(telemetry, "engine_temperature") and telemetry.engine_temperature > 90)
                    else 0.1
                ),
                wheel_slip_ratio=0.0,
                gradient_permille=0.0,
                state="RUN",
            )

            ai_analysis = ai_engine.analyze(ai_input)
            risk_score = 100.0 - ai_analysis.health_index

            async with AsyncSessionLocal() as session:
                repo = DatabaseRepository(session)
                rec_text = ", ".join(ai_analysis.alerts) if ai_analysis.alerts else "System Normal"
                await repo.save_ai_result(
                    loco_id=loco_id,
                    risk_score=risk_score,
                    recommendation=rec_text,
                )

            if self.event_bus:
                await self.event_bus.publish(
                    "ai_analysis",
                    ai_analysis.model_dump(mode="json"),
                )

            if risk_score >= 30.0 or ai_analysis.alerts:
                metadata = {
                    "health_index": ai_analysis.health_index,
                    "penalties": {
                        "temp": ai_analysis.temperature_penalty,
                        "vib": ai_analysis.vibration_penalty,
                        "slip": ai_analysis.slip_penalty,
                    },
                }

                severity = (
                    AlertSeverity.CRITICAL
                    if risk_score >= 50.0
                    else AlertSeverity.WARNING
                )

                alert_msg = "ИИ обнаружил снижение Health Index до {:.1f}%".format(
                    ai_analysis.health_index
                )
                if ai_analysis.alerts:
                    alert_msg += f" Ошибки: {', '.join(ai_analysis.alerts)}"

                await self.alert_manager.create_alert(
                    locomotive_id=loco_id,
                    alert_type=AlertType.AI_HEALTH_DROP,
                    severity=severity,
                    message=alert_msg,
                    metadata=metadata,
                )

        except Exception:
            logger.exception("Pipeline error for %s", loco_id)

    async def add_processor(self, processor: Callable) -> None:
        self._processors.append(processor)
