"""
data_source/locomotive_simulator.py - Симулятор локомотивов
Генерирует реалистичные телеметрические данные для тестирования
"""
import asyncio
import random
from datetime import datetime
from typing import Dict, Optional, List
import math

from core import LocomotiveTelemetry, DataQuality, LocomotiveStatus
from .abstract import DataSourceBase


class LocomotiveSimulator(DataSourceBase):
    """
    Симулятор генерирует телеметрию локомотивов:
    - Скорость (со сгладиванием)
    - Температура двигателя
    - Давление масла
    - Уровень топлива
    - GPS координаты
    """
    
    def __init__(self, num_locomotives: int = 5):
        super().__init__("LocomotiveSimulator")
        self.num_locomotives = num_locomotives
        
        # Состояние каждого локомотива (для реалистичной симуляции)
        self._locomotive_states: Dict[str, Dict] = {}
        self._initialize_locomotives()
        self._update_interval = 0.1  # 100ms между обновлениями
    
    def _initialize_locomotives(self) -> None:
        """Инициализировать состояние локомотивов с разными маршрутами"""
        routes = [
            {"name": "north", "start_lat": 43.2450, "start_lon": 76.9402, "direction": 0},  # Север
            {"name": "south", "start_lat": 43.2450, "start_lon": 76.9402, "direction": 180},  # Юг
            {"name": "east", "start_lat": 43.2450, "start_lon": 76.9402, "direction": 90},  # Восток
            {"name": "west", "start_lat": 43.2450, "start_lon": 76.9402, "direction": 270},  # Запад
            {"name": "northeast", "start_lat": 43.2450, "start_lon": 76.9402, "direction": 45},  # Северо-восток
        ]
        
        for i in range(self.num_locomotives):
            loco_id = f"LOC-{i+1:03d}"
            route = routes[i % len(routes)]  # Циклически назначать маршруты
            self._locomotive_states[loco_id] = {
                "speed": random.uniform(0, 30),  # Начальная скорость
                "engine_temp": 60.0,              # Стабильная температура
                "oil_pressure": 4.0,
                "fuel_level": random.uniform(40, 100),
                "brake_pressure": 0.0,
                "latitude": route["start_lat"] + random.uniform(-0.05, 0.05),  # Небольшое отклонение
                "longitude": route["start_lon"] + random.uniform(-0.05, 0.05),
                "km_mark": 0.0,
                "wheel_rpm": [0.0] * 4,
                "is_accelerating": random.choice([True, False]),
                "target_speed": random.uniform(50, 150),
                "fuel_consumption_rate": 0.5,  # Л/км
                "route_direction": route["direction"],  # Направление маршрута в градусах
                "route_name": route["name"],
            }
    
    async def connect(self) -> None:
        """Подключить симулятор"""
        await super().connect()
        # Запустить background task симуляции
        asyncio.create_task(self._simulate_loop())
    
    async def _simulate_loop(self) -> None:
        """Background loop для обновления состояния локомотивов"""
        while self._is_connected:
            await self._update_all_locomotives()
            await asyncio.sleep(self._update_interval)
    
    async def _update_all_locomotives(self) -> None:
        """Обновить состояние всех локомотивов"""
        for loco_id in self._locomotive_states:
            self._update_locomotive_state(loco_id)
    
    def _update_locomotive_state(self, locomotive_id: str) -> None:
        """Реалистично обновить состояние одного локомотива"""
        state = self._locomotive_states[locomotive_id]
        
        # 1. Симуляция скорости (реалистичное ускорение/замедление)
        if state["is_accelerating"]:
            # Ускорение (до целевой скорости)
            if state["speed"] < state["target_speed"]:
                state["speed"] += random.uniform(0.5, 2.0)
                state["speed"] = min(state["speed"], state["target_speed"])
            elif random.random() < 0.05:  # Иногда меняем цель
                state["is_accelerating"] = False
                state["target_speed"] = random.uniform(20, 80)
        else:
            # Замедление
            if state["speed"] > state["target_speed"]:
                state["speed"] -= random.uniform(0.5, 1.5)
                state["speed"] = max(state["speed"], state["target_speed"])
            elif random.random() < 0.05:  # Иногда ускоряемся
                state["is_accelerating"] = True
                state["target_speed"] = random.uniform(80, 180)
        
        # 2. Температура (зависит от работы двигателя)
        base_temp = 60 + (state["speed"] / 200) * 40  # Макс 100°C
        state["engine_temp"] = base_temp + random.uniform(-2, 2)
        
        # 3. Давление масла (зависит от работы)
        base_pressure = 2.0 + (state["speed"] / 200) * 6  # Макс ~8 бар
        state["oil_pressure"] = max(0, base_pressure + random.uniform(-0.5, 0.5))
        
        # 4. Уровень топлива (истощается при работе)
        state["fuel_level"] -= (state["fuel_consumption_rate"] * state["speed"] / 100) * 0.001
        state["fuel_level"] = max(0, state["fuel_level"])
        
        # Иногда "дозаправляем"
        if state["fuel_level"] < 10 and random.random() < 0.01:
            state["fuel_level"] = 100
        
        # 5. Давление тормоза (зависит от замедления)
        if state["speed"] < state["target_speed"] - 10:
            state["brake_pressure"] = random.uniform(3, 6)
        else:
            state["brake_pressure"] = random.uniform(0, 2)
        
        # 6. GPS координаты (движение по индивидуальному маршруту)
        state["km_mark"] += state["speed"] * (self._update_interval / 3600)
        
        # Основное направление маршрута + небольшой случайный поворот для реализма
        base_angle = math.radians(state["route_direction"])
        turn_factor = (state["km_mark"] / 500) * 0.05  # Поворот каждые 500 км
        angle = base_angle + turn_factor + random.uniform(-0.01, 0.01)  # Небольшой шум
        
        # Увеличить скорость движения для видимости на карте
        move_factor = (state["speed"] / 1000) * 0.01  # Увеличено для заметного движения
        state["latitude"] += move_factor * math.sin(angle)
        state["longitude"] += move_factor * math.cos(angle)
        
        # 7. RPM осей
        wheel_base_rpm = (state["speed"] / 60) * 100  # ~1 оборот в сек per км/ч
        state["wheel_rpm"] = [
            wheel_base_rpm + random.uniform(-5, 5) for _ in range(4)
        ]
    
    async def get_telemetry(self, locomotive_id: str) -> Optional[LocomotiveTelemetry]:
        """Получить текущую телеметрию локомотива"""
        if locomotive_id not in self._locomotive_states:
            return None
        
        if not self._is_connected:
            return None
        
        state = self._locomotive_states[locomotive_id]
        
        # Определить качество данных (обычно хорошее, иногда плохое)
        data_quality = DataQuality.GOOD
        if random.random() < 0.05:  # 5% шанс плохих данных
            data_quality = DataQuality.POOR
        
        return LocomotiveTelemetry(
            locomotive_id=locomotive_id,
            speed=round(state["speed"], 2),
            engine_temperature=round(state["engine_temp"], 1),
            oil_pressure=round(state["oil_pressure"], 2),
            fuel_level=round(state["fuel_level"], 1),
            brake_pressure=round(state["brake_pressure"], 2),
            wheel_rpm=[round(rpm, 1) for rpm in state["wheel_rpm"]],
            latitude=round(state["latitude"], 4),
            longitude=round(state["longitude"], 4),
            kilometer_mark=round(state["km_mark"], 1),
            data_quality=data_quality,
            timestamp=datetime.utcnow()
        )
    
    async def get_all_locomotives_telemetry(self) -> Dict[str, LocomotiveTelemetry]:
        """Получить телеметрию всех локомотивов"""
        telemetries = {}
        for loco_id in self._locomotive_states:
            telemetry = await self.get_telemetry(loco_id)
            if telemetry:
                telemetries[loco_id] = telemetry
        return telemetries
    
    async def inject_anomaly(self, locomotive_id: str, anomaly_type: str = "overheat") -> None:
        """
        Внедрить аномалию для тестирования AI детектора
        anomaly_type: "overheat", "fuel_leak", "sensor_malfunction"
        """
        if locomotive_id not in self._locomotive_states:
            return
        
        state = self._locomotive_states[locomotive_id]
        
        if anomaly_type == "overheat":
            state["engine_temp"] = 110 + random.uniform(-5, 5)
        elif anomaly_type == "fuel_leak":
            state["fuel_consumption_rate"] = 2.0  # Увеличить потребление в 4 раза
        elif anomaly_type == "sensor_malfunction":
            # Случайные значения датчиков
            pass
