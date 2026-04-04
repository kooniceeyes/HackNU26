from sqlalchemy.future import select
from .models import Telemetry, Locomotive, AIResult
from .connection import Base

class DatabaseRepository:
    def __init__(self, session):
        self.session = session

    async def save_telemetry(self, t_data):
        # Ожидаем Pydantic model или dict
        if hasattr(t_data, "model_dump"):
            data_dict = t_data.model_dump()
        elif hasattr(t_data, "dict"):
            data_dict = t_data.dict()
        else:
            data_dict = t_data
        
        # Фильтруем только те поля, которые есть в модели Telemetry
        valid_keys = {
            "locomotive_id",
            "timestamp",
            "speed",
            "engine_temperature",
            "temperature",
            "oil_pressure",
            "fuel_level",
            "brake_pressure",
            "wheel_rpm",
            "latitude",
            "longitude",
            "kilometer_mark",
            "data_quality",
        }
        filtered_data = {k: v for k, v in data_dict.items() if k in valid_keys}
        
        if "engine_temperature" in data_dict and "engine_temperature" not in filtered_data:
            filtered_data["engine_temperature"] = data_dict["engine_temperature"]
        if "temperature" in data_dict and "engine_temperature" not in filtered_data:
            filtered_data["engine_temperature"] = data_dict["temperature"]
             
        db_record = Telemetry(**filtered_data)
        self.session.add(db_record)
        await self.session.commit()
        return db_record

    async def save_ai_result(self, loco_id: str, risk_score: float, recommendation: str):
        res = AIResult(locomotive_id=loco_id, analysis_type="anomaly_detection", risk_score=risk_score, recommendation=recommendation)
        self.session.add(res)
        await self.session.commit()
        return res

    async def get_recent_telemetry(self, loco_id: str, limit: int = 100):
        stmt = select(Telemetry).where(Telemetry.locomotive_id == loco_id).order_by(Telemetry.timestamp.desc()).limit(limit)
        result = await self.session.execute(stmt)
        return result.scalars().all()
