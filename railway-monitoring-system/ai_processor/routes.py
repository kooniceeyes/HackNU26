from fastapi import APIRouter
from .schemas import TelemetryIn, HealthAnalysis
from .engine import AIEngine
from .rules import TemperaturePenalty, VibrationPenalty, SlipPenalty, SystemAlerts

# Инстанс FastAPI роутера
router = APIRouter(prefix="/ai", tags=["AI Engine"])

# Настраиваем Singleton для AI движка на весь сервер:
ai_engine = AIEngine()
ai_engine.add_penalty_rule(TemperaturePenalty())
ai_engine.add_penalty_rule(VibrationPenalty())
ai_engine.add_penalty_rule(SlipPenalty())
ai_engine.add_alert_rule(SystemAlerts())

@router.get("/health")
async def get_health():
    """Ендпоинт проверки живет ли AI Engine."""
    return {"status": "AI Engine is operational", "active_rules": len(ai_engine.penalty_rules) + len(ai_engine.alert_rules)}

@router.post("/analyze", response_model=HealthAnalysis)
async def run_analysis(telemetry: TelemetryIn):
    """
    Эндпоинт для прямого вызова анализа по одному окну телеметрии.
    Не рекомендуется использовать напрямую внутри одного бэкенда.
    Создано для тестирования.
    """
    return ai_engine.analyze(telemetry)
