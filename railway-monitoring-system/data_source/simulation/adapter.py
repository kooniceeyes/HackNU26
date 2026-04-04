import asyncio
from datetime import datetime
from typing import Dict, Optional, List

from core import LocomotiveTelemetry, DataQuality
from ..abstract import DataSourceBase
from .engine import TrainPhysicalModel
from .config import LOCOMOTIVES

class RealisticLocomotiveSimulator(DataSourceBase):
    """
    Адаптер, который оборачивает физическую модель (TrainPhysicalModel) 
    и представляет её как IDataSource для внутреннего Pipeline проекта (FastAPI).
    """
    def __init__(self, locomotive_ids: List[str]):
        super().__init__("RealisticLocomotiveSimulator")
        self.locomotive_ids = locomotive_ids
        
        # Словарь объектов физической модели {loco_id: TrainPhysicalModel}
        self.engines: Dict[str, TrainPhysicalModel] = {}
        self._update_interval = 1.0 
        self._time_scale = 10.0 # Ускорение времени в симуляции
        
        self._init_engines()

    def _init_engines(self):
        """Создает отдельную физическую модель для каждого ID"""
        available_loco_types = list(LOCOMOTIVES.keys())
        
        for i, loco_id in enumerate(self.locomotive_ids):
            # Каждому локомотиву даем свой тип по кругу
            loco_type = available_loco_types[i % len(available_loco_types)]
            engine = TrainPhysicalModel(locomotive_key=loco_type)
            self.engines[loco_id] = engine

    async def connect(self) -> None:
        """Подключение и старт внутреннего цикла симуляции"""
        await super().connect()
        asyncio.create_task(self._simulation_loop())

    async def _simulation_loop(self) -> None:
        """Один раз в секунду просчитываем физику с учетом TIME_SCALE"""
        while self._is_connected:
            dt = self._update_interval * self._time_scale
            for loco_id, engine in self.engines.items():
                engine.update(dt=dt)
                
            await asyncio.sleep(self._update_interval)

    async def get_all_locomotives_telemetry(self) -> Dict[str, LocomotiveTelemetry]:
        """Получить телеметрию всех локомотивов"""
        telemetries = {}
        for loco_id in self.engines:
            telemetry = await self.get_telemetry(loco_id)
            if telemetry:
                telemetries[loco_id] = telemetry
        return telemetries
    async def get_telemetry(self, locomotive_id: str) -> Optional[LocomotiveTelemetry]:
        """Интерфейс для DataPipelineService. Маппинг из engine.* в LocomotiveTelemetry Pydantic Model"""
        if locomotive_id not in self.engines or not self._is_connected:
            return None
            
        engine = self.engines[locomotive_id]
        
        # Если локомотив приехал - можно сделать reset или оставить
        if engine.state == "ARRIVED":
            engine.reset()
            
        km_mark = engine.position / 1000.0
        lat, lon = engine.interpolate_geo(km_mark)
        
        return LocomotiveTelemetry(
            locomotive_id=locomotive_id,
            speed=round(engine.speed * 3.6, 2),  # m/s -> km/h
            engine_temperature=round(engine.motor_temp, 1),
            oil_pressure=round(engine.oil_pressure, 2),
            fuel_level=round(min(100.0, max(0.0, 100.0 - (engine.fuel_used_l / 2000) * 100)), 1), # Имитация остатка топлива
            brake_pressure=round(engine.brake_pressure, 2),
            wheel_rpm=[round(engine.speed * 60 * 10.5, 1)] * 4,
            latitude=round(lat, 5),
            longitude=round(lon, 5),
            kilometer_mark=round(km_mark, 2),
            data_quality=DataQuality.GOOD,
            timestamp=datetime.utcnow()
        )

    # ---- Методы управления симуляцией внешним API ----
    
    async def inject_anomaly(self, locomotive_id: str, anomaly_type: str = "overheat") -> None:
        """Тестовый энпоинт внедрения аномалий"""
        if locomotive_id not in self.engines: return
        engine = self.engines[locomotive_id]
        
        if anomaly_type == "overheat":
            engine.motor_temp += 150.0
        elif anomaly_type == "vibration":
            engine.wheel_slip = 1.0 # Вызовет рост вибрации
