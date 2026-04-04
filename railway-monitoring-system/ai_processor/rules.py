from abc import ABC, abstractmethod
from typing import List, Tuple, Dict
from collections import deque
from datetime import datetime
from .schemas import TelemetryIn

# --- Контракты ---
class PenaltyRule(ABC):
    @abstractmethod
    def compute(self, telemetry: TelemetryIn) -> float: 
        """Возвращает размер штрафных баллов (0-100)"""
        pass

class AlertRule(ABC):
    @abstractmethod
    def detect(self, telemetry: TelemetryIn, state: dict) -> List[str]: 
        """Определяет критические состояния"""
        pass


# --- Реализации правил штрафов ---
class TemperaturePenalty(PenaltyRule):
    def compute(self, telemetry: TelemetryIn) -> float:
        critical_temperature = 95.0
        if telemetry.state == "UPHILL":
            critical_temperature += 10.0
        
        overload = max(0.0, telemetry.motor_temperature_c - critical_temperature)
        # 1 градус перегрева = 1.5 штрафных балла, макс 40 баллов.
        return min(40.0, overload * 1.5)


class VibrationPenalty(PenaltyRule):
    def compute(self, telemetry: TelemetryIn) -> float:
        # Вибрация выше 0.35 начинает давать штрафы
        return min(35.0, max(0.0, telemetry.vibration_level - 0.35) * 35.0)


class SlipPenalty(PenaltyRule):
    def compute(self, telemetry: TelemetryIn) -> float:
        # Проскальзывание линейно увеличивает штраф до 25 баллов
        return min(25.0, telemetry.wheel_slip_ratio * 50.0)


# --- Реализации правил алертов ---
class SystemAlerts(AlertRule):
    def detect(self, telemetry: TelemetryIn, state: dict) -> List[str]:
        alerts = []
        
        # Получаем изоляцию данных только для этого локомотива
        history: deque = state.setdefault("vibration_history", deque())
        
        # Кладем текущее значение
        history.append((telemetry.timestamp, telemetry.vibration_level))
        
        # Очищаем объекты старше 3 секунд
        window_start = telemetry.timestamp.timestamp() - 3.0
        while history and history[0][0].timestamp() < window_start:
            history.popleft()
            
        # Логика: если на протяжении всех последних 3 секунд вибрация > 0.8
        if history and all(level > 0.8 for _, level in history):
            span = telemetry.timestamp.timestamp() - history[0][0].timestamp()
            if span >= 3.0:
                alerts.append("CRITICAL: vibration_level > 0.8 for 3 seconds")
                
        # Логика: высокий ток тяги
        if telemetry.state == "RUN" and telemetry.traction_current_a > 1100:
            alerts.append("WARNING: high traction current in RUN state")
            
        # Логика: сильное проскальзывание (начинается потеря тяги)
        if telemetry.wheel_slip_ratio > 0.35:
            alerts.append("WARNING: excessive wheel slip")
            
        return alerts
