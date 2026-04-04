"""
ai_processor/abstract.py - Базовый класс для ИИ модулей
"""
from typing import Dict, Any, List
from datetime import datetime

from core import IAIProcessor, IAnomalyDetector, LocomotiveTelemetry, AIAnalysisResult, AnomalyDetection

class AIProcessorBase(IAIProcessor):
    """Базовый класс для всех моделей ИИ"""
    def __init__(self, model_version: str = "1.0"):
        self.model_version = model_version
        self._is_ready = False
        
    def get_model_version(self) -> str:
        return self.model_version
        
    async def is_ready(self) -> bool:
        return self._is_ready
        
    def _create_result(self, locomotive_id: str, analysis_type: str, result: Dict[str, Any], score: float) -> AIAnalysisResult:
        """Вспомогательный метод создания стандартизированного ответа"""
        return AIAnalysisResult(
            locomotive_id=locomotive_id,
            analysis_type=analysis_type,
            result=result,
            confidence_score=score,
            model_version=self.model_version,
            timestamp=datetime.utcnow()
        )
