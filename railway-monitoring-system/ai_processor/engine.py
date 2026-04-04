from typing import List, Dict
from datetime import datetime

from .schemas import TelemetryIn, HealthAnalysis
from .rules import PenaltyRule, AlertRule

class AIEngine:
    """
    Анализирует телеметрию с локомотивов в реальном времени.
    Умеет считать Health Index, высчитывать штрафы и генерировать Алерты на основе окон сглаживания.
    """
    def __init__(self):
        self.penalty_rules: List[PenaltyRule] = []
        self.alert_rules: List[AlertRule] = []
        # Сохранение состояния изолированно (в памяти) для каждого локомотива
        self._locomotive_states: Dict[str, dict] = {}

    def add_penalty_rule(self, rule: PenaltyRule):
        self.penalty_rules.append(rule)

    def add_alert_rule(self, rule: AlertRule):
        self.alert_rules.append(rule)

    def _get_state(self, loco_id: str) -> dict:
        if loco_id not in self._locomotive_states:
            self._locomotive_states[loco_id] = {}
        return self._locomotive_states[loco_id]

    def analyze(self, telemetry: TelemetryIn) -> HealthAnalysis:
        # Получаем изолированное состояние конкретного локомотива
        state = self._get_state(telemetry.locomotive_id)
        
        # 1. Расчет штрафов (Penalties)
        # Сумма всех штрафов отнимается из 100
        penalties = {"temperature": 0.0, "vibration": 0.0, "slip": 0.0, "other": 0.0}
        total_penalty = 0.0
        
        for rule in self.penalty_rules:
            val = rule.compute(telemetry)
            total_penalty += val
            
            rule_name = rule.__class__.__name__.lower()
            if "temperature" in rule_name: penalties["temperature"] += val
            elif "vibration" in rule_name: penalties["vibration"] += val
            elif "slip" in rule_name: penalties["slip"] += val
            else: penalties["other"] += val

        # Индекс от 0 до 100
        health_index = max(0.0, min(100.0, 100.0 - total_penalty))

        # 2. Детекция алертов из правил (Alerts)
        alerts = []
        for rule in self.alert_rules:
            alerts.extend(rule.detect(telemetry, state))

        return HealthAnalysis(
            locomotive_id=telemetry.locomotive_id,
            timestamp=telemetry.timestamp,
            health_index=health_index,
            temperature_penalty=penalties["temperature"],
            vibration_penalty=penalties["vibration"],
            slip_penalty=penalties["slip"],
            alerts=alerts
        )
