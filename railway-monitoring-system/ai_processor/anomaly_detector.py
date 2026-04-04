"""
ai_processor/anomaly_detector.py - Алгоритм выявления аномалий
Использует заглушку Scikit-Learn IsolationForest или простую логику.
"""
from typing import List, Dict, Any, Tuple
import asyncio
from datetime import datetime
import numpy as np # Для реальных моделей, здесь мок

from core import (
    IAnomalyDetector, LocomotiveTelemetry, AnomalyDetection, 
    AIAnalysisResult
)
from .abstract import AIProcessorBase

class AnomalyDetector(AIProcessorBase, IAnomalyDetector):
    """
    Детектор аномалий (Predictive Maintenance)
    Анализирует паттерны поведения локомотива и предсказывает поломки.
    В Production: TensorFlow / PyTorch / Scikit-Learn модели.
    """
    
    def __init__(self, threshold_score: float = 0.85):
        super().__init__(model_version="v2.1-isolation-forest")
        self.threshold_score = threshold_score
        
    async def load_model(self) -> None:
        """Эмуляция долгой загрузки .pkl или .h5 модели из файловой системы"""
        print(f"[AI] Загрузка модели {self.model_version}...")
        await asyncio.sleep(1.0)
        self._is_ready = True
        print(f"[AI] Модель загружена. Порог чувствительности: {self.threshold_score}")
        
    async def analyze(self, telemetry: LocomotiveTelemetry) -> AIAnalysisResult:
        """Реализация IAIProcessor"""
        anomaly = await self.detect_anomaly(telemetry)
        
        result_dict = {
            "is_anomaly": anomaly.is_anomaly,
            "anomaly_type": anomaly.anomaly_type,
            "affected_parameters": anomaly.affected_parameters,
            "recommendations": anomaly.recommendations
        }
        
        return self._create_result(
            locomotive_id=telemetry.locomotive_id,
            analysis_type="anomaly_detection",
            result=result_dict,
            score=anomaly.confidence
        )

    async def detect_anomaly(self, telemetry: LocomotiveTelemetry) -> AnomalyDetection:
        """
        Собственно алгоритм (Mock-ML для каркаса).
        Здесь происходит Feature Engineering (temperature/speed, fuel/distance ratio и т.д.)
        и Inference модели (model.predict(features))
        """
        is_anomaly = False
        anomaly_score = 0.05
        anomaly_type = None
        affected_params = []
        recommendations = []
        confidence = 0.95
        
        # ЭМУЛЯЦИЯ ЛОГИКИ ИИ:
        
        # 1. Паттерн "Перегрев при нормальной работе"
        # Если скорость небольшая, а температура растёт непредсказуемо
        if telemetry.speed < 50.0 and telemetry.engine_temperature > 95.0:
            is_anomaly = True
            anomaly_score = 0.88
            anomaly_type = "engine_stress_low_speed"
            affected_params.append("engine_temperature")
            recommendations.extend([
                "Проверить систему охлаждения",
                "Возможное загрязнение фильтров"
            ])
            
        # 2. Паттерн "Утечка топлива"
        # Резкое падение уровня топлива без нагрузки (или в истории)
        # В реальной системе мы бы смотрели на delta_fuel / delta_distance
        elif telemetry.fuel_level < 15.0 and telemetry.speed > 80.0:
             anomaly_score = 0.60
             
        # 3. Асинхронность осей (проскальзывание/юз)
        # Если разница RPM осей слишком велика
        if telemetry.wheel_rpm and len(telemetry.wheel_rpm) > 1:
             avg_rpm = sum(telemetry.wheel_rpm) / len(telemetry.wheel_rpm)
             max_diff = max(abs(rpm - avg_rpm) for rpm in telemetry.wheel_rpm)
             
             if max_diff > 15.0: # Порог (допустим)
                 is_anomaly = True
                 anomaly_score = 0.92
                 anomaly_type = "wheel_slip"
                 affected_params.append("wheel_rpm")
                 recommendations.append("Проверка тягового электродвигателя или износа колесной пары")

        return AnomalyDetection(
            locomotive_id=telemetry.locomotive_id,
            is_anomaly=is_anomaly,
            anomaly_score=anomaly_score,
            anomaly_type=anomaly_type if is_anomaly else "normal",
            affected_parameters=affected_params,
            confidence=confidence,
            recommendations=recommendations,
            timestamp=telemetry.timestamp
        )
        
    async def train(self, training_data: List[LocomotiveTelemetry]) -> None:
         """Переобучение модели."""
         print(f"[AI] Получено {len(training_data)} сэмплов для дообучения модели...")
         self._is_ready = False
         # model.fit(...)
         await asyncio.sleep(2.0)
         self.model_version = f"v3.0-updated-{int(datetime.utcnow().timestamp())}"
         self._is_ready = True
         print(f"[AI] Обучение завершено. Новая версия: {self.model_version}")
