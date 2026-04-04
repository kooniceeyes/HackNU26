"""
data_source/abstract.py - Абстрактный класс источника данных
"""
from abc import ABC, abstractmethod
from typing import Optional
from core import IDataSource, LocomotiveTelemetry


class DataSourceBase(IDataSource):
    """Базовый класс для источников данных"""
    
    def __init__(self, name: str):
        self.name = name
        self._is_connected = False
    
    async def connect(self) -> None:
        """Подключиться"""
        self._is_connected = True
        print(f"[{self.name}] Connected")
    
    async def disconnect(self) -> None:
        """Отключиться"""
        self._is_connected = False
        print(f"[{self.name}] Disconnected")
    
    async def is_connected(self) -> bool:
        """Проверить соединение"""
        return self._is_connected
    
    @abstractmethod
    async def get_telemetry(self, locomotive_id: str) -> Optional[LocomotiveTelemetry]:
        """Получить телеметрию - реализуется в подклассах"""
        pass
