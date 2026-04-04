"""
ai_processor/__init__.py - Модуль анализа ИИ
"""
from .abstract import AIProcessorBase
from .anomaly_detector import AnomalyDetector
from .engine import AIEngine
from .schemas import TelemetryIn, HealthAnalysis
from .routes import router, ai_engine

__all__ = ["AIProcessorBase", "AnomalyDetector"]
