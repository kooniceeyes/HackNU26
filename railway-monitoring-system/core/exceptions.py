"""
core/exceptions.py - Пользовательские исключения
"""


class RailwaySystemException(Exception):
    """Базовое исключение системы"""
    pass


class LocomotiveNotFoundException(RailwaySystemException):
    """Локомотив не найден"""
    def __init__(self, locomotive_id: str):
        self.locomotive_id = locomotive_id
        super().__init__(f"Locomotive not found: {locomotive_id}")


class TelemetryException(RailwaySystemException):
    """Ошибка при работе с телеметрией"""
    pass


class AIProcessorException(RailwaySystemException):
    """Ошибка в AI процессоре"""
    pass


class DatabaseException(RailwaySystemException):
    """Ошибка БД"""
    pass


class AuthenticationException(RailwaySystemException):
    """Ошибка аутентификации"""
    pass


class PermissionDeniedException(RailwaySystemException):
    """Недостаточно разрешений"""
    def __init__(self, message: str = "Permission denied"):
        super().__init__(message)


class DataSourceException(RailwaySystemException):
    """Ошибка источника данных"""
    pass


class ConfigurationException(RailwaySystemException):
    """Ошибка конфигурации"""
    pass


class ServiceException(RailwaySystemException):
    """Ошибка сервиса"""
    pass


class ValidationException(RailwaySystemException):
    """Ошибка валидации"""
    def __init__(self, field: str, message: str):
        self.field = field
        super().__init__(f"Validation error in {field}: {message}")
