# Как расширять систему (HOW TO EXTEND RMS)

Архитектура системы построена на принципах **Dependency Injection (внедрение зависимостей)** и **Clean Architecture (чистая архитектура)**. Это означает, что вы можете добавлять новые модули, не меняя существующий код (Принцип открытости/закрытости из SOLID).

## 1. Как добавить новый источник данных (Новые датчики)

Предположим, КТЖ закупила новые локомотивы с проприетарным протоколом Siemens.

1. **Создание адаптера:**
   Создайте класс, реализующий интерфейс `core.IDataSource` в `data_source/siemens_adapter.py`:

   ```python
   from core import IDataSource, LocomotiveTelemetry
   
   class SiemensDataSource(IDataSource):
       async def connect(self):
           # Логика TCP/MQTT подключения
           pass
           
       async def get_telemetry(self, locomotive_id: str) -> LocomotiveTelemetry:
           # Парсинг данных
           return LocomotiveTelemetry(...)
           
       # ...
   ```

2. **Внедрение в Pipeline:**
   В `main.py` (или DI контейнере) просто замените или добавьте источник:
   ```python
   data_source = SiemensDataSource(ip="10.0.0.5")
   pipeline = DataPipelineService(data_source=data_source, ...)
   ```

## 2. Как добавить или заменить модель ИИ

Если команда Data Science разработала новую нейросеть (например, на PyTorch):

1. **Создание процессора:**
   в `ai_processor/advanced_pytorch_model.py`:
   ```python
   from core import IAnomalyDetector, AIAnalysisResult
   
   class PyTorchAnomalyDetector(IAnomalyDetector):
       async def load_model(self):
           self.model = torch.load("models/v4.pt")
           
       async def detect_anomaly(self, telemetry) -> AnomalyDetection:
           tensor_data = convert_to_tensor(telemetry)
           prediction = self.model(tensor_data)
           return AnomalyDetection(is_anomaly=prediction > 0.9, ...)
   ```

2. **Замена в главном файле:**
   Просто подставляете новый класс в `DataPipelineService`. Логика пайплайна не сломается.

## 3. Добавление нового процесса (например, Уведомления в Telegram)

Система использует Event Bus (Pub/Sub).

1. В `alerts/notification_handlers/telegram.py` подпишитесь на события:
   ```python
   class TelegramNotifier(INotificationHandler):
       def __init__(self, event_bus: IEventBus):
           # Слушаем все события типа "alert_created"
           event_bus.subscribe("alert_created", self.handle_alert)
           
       async def handle_alert(self, event_type, alert_data):
           if alert_data.severity == "CRITICAL":
               await send_telegram_msg(f"АВАРИЯ: {alert_data.message}")
   ```

## 4. Разделение ролей пользователей

Логика ролей:
- **Машинист (DRIVER):** Видит только свой локомотив. Получает алерты мгновенно через WebSocket.
- **Диспетчер (DISPATCHER):** Видит список ВСЕХ локомотивов на маршруте, сортировку по статусу. Подтверждает (Acknowledge) алерты, чтобы машинист видел, что помощь в пути.
- **Аналитик (ANALYST):** Не видит real-time дашборд. Видит исторические данные (TelemetryRepository) и предсказания ИИ (AIAnalysisResultModel) для составления отчетов о необходимости ТО.

В FastAPI роутах доступ ограничивается через Dependency Injection:
```python
@app.get("/locomotives/{id}")
async def get_loco(id: str, user = Depends(RequireRole([UserRole.DISPATCHER, UserRole.DRIVER]))):
    if user.role == UserRole.DRIVER and user.locomotive_id != id:
        raise PermissionDeniedException()
```
