"""
main.py - FastAPI entrypoint for Railway Monitoring System.
"""
import asyncio
import os
import uuid
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import select, func

from ai_processor import AnomalyDetector
from ai_processor.routes import router as ai_router
from core.interfaces import IAlertRepository, IEventBus, ITelemetryRepository
from core.models import AlertResponse, LocomotiveTelemetry
from data_source import RealisticLocomotiveSimulator
from database.connection import AsyncSessionLocal, Base, engine
from database.models import Locomotive
from database.repositories import AlertRepository, TelemetryRepository
from services.alert_service import AlertService
from services.data_pipeline import DataPipelineService

BASE_DIR = Path(__file__).resolve().parent
UI_DIR = BASE_DIR / "ui"

USE_SIMULATOR = os.getenv("USE_SIMULATOR", "1").lower() in {"1", "true", "yes"}

LOCO_IDS = [f"LOC-{i + 1:03d}" for i in range(5)]


class InMemoryEventBus(IEventBus):
    """Simple in-memory event bus for WebSocket streaming."""

    def __init__(self) -> None:
        self.subscribers: Dict[str, Dict[str, Callable[[str, Dict[str, Any]], Any]]] = {}

    async def publish(self, event_type: str, data: Dict[str, Any]) -> None:
        handlers: List[Callable[[str, Dict[str, Any]], Any]] = []
        handlers.extend(self.subscribers.get(event_type, {}).values())
        handlers.extend(self.subscribers.get("*", {}).values())

        if not handlers:
            return

        tasks = [handler(event_type, data) for handler in handlers]
        await asyncio.gather(*tasks, return_exceptions=True)

    async def subscribe(
        self, event_type: str, handler: Callable[[str, Dict[str, Any]], Any]
    ) -> str:
        sub_id = str(uuid.uuid4())
        self.subscribers.setdefault(event_type, {})[sub_id] = handler
        return sub_id

    async def unsubscribe(self, subscription_id: str) -> bool:
        for handlers in self.subscribers.values():
            if subscription_id in handlers:
                del handlers[subscription_id]
                return True
        return False


class DBTelemetryRepoAdapter(ITelemetryRepository):
    """Telemetry repository adapter backed by SQLAlchemy."""

    async def add(self, item: Any) -> str:
        async with AsyncSessionLocal() as session:
            repo = TelemetryRepository(session)
            return await repo.add(item)

    async def get(self, item_id: str) -> Optional[Any]:
        async with AsyncSessionLocal() as session:
            repo = TelemetryRepository(session)
            return await repo.get(item_id)

    async def list(self, skip: int = 0, limit: int = 100) -> List[Any]:
        async with AsyncSessionLocal() as session:
            repo = TelemetryRepository(session)
            return await repo.list(skip=skip, limit=limit)

    async def update(self, item_id: str, data: Dict[str, Any]) -> Optional[Any]:
        async with AsyncSessionLocal() as session:
            repo = TelemetryRepository(session)
            return await repo.update(item_id, data)

    async def delete(self, item_id: str) -> bool:
        async with AsyncSessionLocal() as session:
            repo = TelemetryRepository(session)
            return await repo.delete(item_id)

    async def add_batch(self, telemetries: List[LocomotiveTelemetry]) -> int:
        async with AsyncSessionLocal() as session:
            repo = TelemetryRepository(session)
            return await repo.add_batch(telemetries)

    async def get_latest(self, locomotive_id: str) -> Optional[LocomotiveTelemetry]:
        async with AsyncSessionLocal() as session:
            repo = TelemetryRepository(session)
            return await repo.get_latest(locomotive_id)

    async def get_history(self, locomotive_id: str, hours: int = 24) -> List[LocomotiveTelemetry]:
        async with AsyncSessionLocal() as session:
            repo = TelemetryRepository(session)
            return await repo.get_history(locomotive_id, hours=hours)


class DBAlertRepoAdapter(IAlertRepository):
    """Alert repository adapter backed by SQLAlchemy."""

    def _to_schema(self, db_obj) -> AlertResponse:
        return AlertResponse.model_validate(db_obj)

    async def add(self, item: Any) -> str:
        async with AsyncSessionLocal() as session:
            repo = AlertRepository(session)
            return await repo.add(item)

    async def get(self, item_id: str) -> Optional[Any]:
        async with AsyncSessionLocal() as session:
            repo = AlertRepository(session)
            db_obj = await repo.get(item_id)
            return repo._to_schema(db_obj) if db_obj else None

    async def list(self, skip: int = 0, limit: int = 100) -> List[Any]:
        async with AsyncSessionLocal() as session:
            repo = AlertRepository(session)
            return await repo.list(skip=skip, limit=limit)

    async def update(self, item_id: str, data: Dict[str, Any]) -> Optional[Any]:
        async with AsyncSessionLocal() as session:
            repo = AlertRepository(session)
            return await repo.update(item_id, data)

    async def delete(self, item_id: str) -> bool:
        async with AsyncSessionLocal() as session:
            repo = AlertRepository(session)
            return await repo.delete(item_id)

    async def get_active_alerts(
        self, locomotive_id: Optional[str] = None
    ) -> List[AlertResponse]:
        async with AsyncSessionLocal() as session:
            repo = AlertRepository(session)
            return await repo.get_active_alerts(locomotive_id)

    async def acknowledge_alert(self, alert_id: str, user_id: str):
        async with AsyncSessionLocal() as session:
            repo = AlertRepository(session)
            return await repo.acknowledge_alert(alert_id, user_id)

    async def resolve_alert(self, alert_id: str) -> bool:
        async with AsyncSessionLocal() as session:
            repo = AlertRepository(session)
            return await repo.resolve_alert(alert_id)


async def init_db() -> None:
    print("Initializing database...")
    import os
    db_path = "ktz_rws_v3.db"
    if os.path.exists(db_path):
        os.remove(db_path)
        print("Old database removed.")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print("Database initialized.")


async def seed_locomotives() -> None:
    print("Seeding locomotives...")
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(func.count(Locomotive.id)))
        if result.scalar_one() > 0:
            print("Locomotives already seeded.")
            return

        session.add_all(
            [
                Locomotive(
                    id=loco_id,
                    number=loco_id,
                    type="electric",
                    status="running",
                )
                for loco_id in LOCO_IDS
            ]
        )
        await session.commit()
    print("Locomotives seeded.")


event_bus = InMemoryEventBus()
telemetry_repo = DBTelemetryRepoAdapter()
alert_repo = DBAlertRepoAdapter()
alert_service = AlertService(alert_repository=alert_repo, event_bus=event_bus)


data_source = RealisticLocomotiveSimulator(locomotive_ids=LOCO_IDS)
anomaly_detector = AnomalyDetector(threshold_score=0.85)

pipeline = DataPipelineService(
    data_source=data_source,
    telemetry_repo=telemetry_repo,
    anomaly_detector=anomaly_detector,
    alert_manager=alert_service,
    event_bus=event_bus,
    locomotive_ids=LOCO_IDS,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    await seed_locomotives()

    if USE_SIMULATOR:
        await pipeline.initialize()
        app.state.pipeline_task = asyncio.create_task(pipeline.process())

    yield

    if USE_SIMULATOR:
        task = getattr(app.state, "pipeline_task", None)
        if task:
            task.cancel()
        await pipeline.shutdown()


app = FastAPI(
    title="Kazakhstan Temir Zholy (KTZ) Monitoring API",
    description="Система мониторинга локомотивов с модулем ИИ",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

if UI_DIR.exists():
    app.mount("/ui", StaticFiles(directory=str(UI_DIR), html=True), name="ui")

app.include_router(ai_router)


@app.get("/")
def read_root():
    return RedirectResponse(url="/ui/")


@app.get("/api/v1/locomotives")
async def get_locomotives() -> dict:
    print("API called: get_locomotives")
    async with AsyncSessionLocal() as session:
        result = await session.execute(select(Locomotive.id))
        loco_ids = [row[0] for row in result.all()]

        if not loco_ids:
            print("No loco_ids")
            return {}

        print(f"Loco ids: {loco_ids}")
        repo = TelemetryRepository(session)
        response: Dict[str, dict] = {}
        for loco_id in loco_ids:
            telemetry = await repo.get_latest(loco_id)
            if telemetry:
                response[loco_id] = telemetry.model_dump(mode="json")
                print(f"Added telemetry for {loco_id}")
            else:
                print(f"No telemetry for {loco_id}")

        print(f"Response: {response}")
        return response


@app.get("/api/v1/alerts")
async def get_active_alerts() -> list[dict]:
    alerts = await alert_service.get_active_alerts()
    return [alert.model_dump(mode="json") for alert in alerts]


@app.post("/api/v1/test-anomaly/{locomotive_id}")
async def trigger_test_anomaly(locomotive_id: str) -> dict:
    if not USE_SIMULATOR:
        raise HTTPException(status_code=400, detail="Simulator is disabled")

    await data_source.inject_anomaly(locomotive_id, anomaly_type="overheat")
    return {"status": f"Anomaly injected for {locomotive_id}"}


@app.websocket("/ws/dashboard")
async def websocket_dashboard(websocket: WebSocket):
    await websocket.accept()
    sub_id = ""

    async def ws_handler(event_type: str, data: dict):
        try:
            await websocket.send_json({"event": event_type, "payload": data})
        except Exception:
            await event_bus.unsubscribe(sub_id)

    sub_id = await event_bus.subscribe("*", ws_handler)

    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        await event_bus.unsubscribe(sub_id)
    except Exception:
        await event_bus.unsubscribe(sub_id)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
