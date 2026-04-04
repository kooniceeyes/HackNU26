import math
import random
from dataclasses import dataclass
from .config import ROUTES, LOCOMOTIVES, WEATHER_ZONES, HISTORY_LIMIT, TIME_SCALE, build_shape

class TrainPhysicalModel:
    """Физическое ядро симуляции для одного состава"""
    def __init__(self, locomotive_key: str = "KZ8A"):
        self.history = []
        self.set_locomotive(locomotive_key)

    def configure_route(self, route_key: str):
        route = ROUTES.get(route_key, ROUTES["astana_almaty"])
        self.route_key = route_key
        self.route_points = route["points"]
        self.route_length_km = float(route["points"][-1]["km"])
        self.route_length_m = self.route_length_km * 1000

    def set_locomotive(self, locomotive_key: str):
        self.locomotive_key = locomotive_key if locomotive_key in LOCOMOTIVES else "KZ8A"
        self.profile = LOCOMOTIVES[self.locomotive_key]
        self.configure_route(self.profile["route_key"])
        self.reset()

    def reset(self):
        p = self.profile
        self.time = 0.0
        self.position = 0.0
        self.speed = 0.0
        self.acceleration = 0.0
        self.altitude = self.route_points[0]["lat"] * 8 + 50

        self.loco_mass = p["loco_mass"]
        self.train_mass = p["train_mass"]
        self.total_mass = self.loco_mass + self.train_mass
        self.max_speed_kmh = p["max_speed_kmh"]
        self.max_speed_ms = self.max_speed_kmh / 3.6
        self.max_traction_force = p["max_traction_force"]
        self.max_brake_force = p["max_brake_force"]
        self.max_power = p["max_power"]
        self.nominal_voltage = p["nominal_voltage"]

        self.throttle = 0.0
        self.brake = 0.0
        self.current = 0.0
        self.voltage = self.nominal_voltage
        self.power_used = 0.0
        self.fuel_used_l = 0.0

        self.motor_temp = p["base_motor_temp"]
        self.oil_temp = p["base_oil_temp"]
        self.oil_pressure = 4.8
        self.brake_pressure = 5.0
        self.wheel_slip = 0.0
        self.vibration = 0.2
        self.state = "STOP"
        self.gradient = 0.0
        self.loco_type = self.profile["type"].lower()  # тип локомотива для расчетов

    def get_target_control(self, position_m: float):
        """Интеллектуальное управление с учетом типа локомотива и условий"""
        progress = position_m / max(self.route_length_m, 1)
        remaining_km = self.route_length_km - position_m / 1000
        loco_type = self.profile["type"].lower()

        # Разные стратегии для разных типов локомотивов
        if "электровоз" in loco_type:
            # Электровозы: более плавное управление, лучшее торможение
            throttle_factor = 0.9
            brake_factor = 1.2
        elif "тепловоз" in loco_type:
            # Тепловозы: менее эффективны на подъемах
            throttle_factor = 0.8
            brake_factor = 1.0
        else:
            throttle_factor = 1.0
            brake_factor = 1.0

        # Учет уклона
        slope_penalty = max(0, self.gradient) * 0.01  # штраф на подъемах
        throttle_factor *= (1.0 - slope_penalty)

        # Фазы движения
        if progress < 0.05:  # Начало маршрута
            return min(0.8 * throttle_factor, 1.0), 0.0
        elif progress < 0.15:  # Разгон
            return min(0.9 * throttle_factor, 1.0), 0.0
        elif progress < 0.75:  # Круиз
            base_throttle = 0.6 + 0.2 * math.sin(progress * math.pi * 2)
            return min(base_throttle * throttle_factor, 1.0), 0.0
        elif remaining_km < 80:  # Подход к станции
            return 0.3 * throttle_factor, 0.1 * brake_factor
        elif remaining_km < 30:  # Торможение
            return 0.1 * throttle_factor, 0.4 * brake_factor
        elif remaining_km < 10:  # Финальное торможение
            return 0.0, 0.7 * brake_factor
        else:
            return 0.5 * throttle_factor, 0.0

    def interpolate_geo(self, route_km: float):
        pts = self.route_points
        if route_km <= pts[0]["km"]: return pts[0]["lat"], pts[0]["lon"]
        if route_km >= pts[-1]["km"]: return pts[-1]["lat"], pts[-1]["lon"]

        for i in range(len(pts) - 1):
            a, b = pts[i], pts[i + 1]
            if a["km"] <= route_km <= b["km"]:
                span = b["km"] - a["km"]
                t = (route_km - a["km"]) / span if span else 0
                return a["lat"] + (b["lat"] - a["lat"]) * t, a["lon"] + (b["lon"] - a["lon"]) * t
        return pts[-1]["lat"], pts[-1]["lon"]

    def _get_weather_zone(self, position_m):
        progress = position_m / max(self.route_length_m, 1)
        for zone in WEATHER_ZONES:
            if zone.start_ratio <= progress < zone.end_ratio:
                return zone
        return WEATHER_ZONES[-1]

    def update(self, dt: float = 1.0):
        if dt <= 0: return

        weather = self._get_weather_zone(self.position)
        self.throttle, self.brake = self.get_target_control(self.position)
        
        progress = self.position / max(self.route_length_m, 1)
        self.gradient = round(3 * math.sin(progress * math.pi * 2.6))
        slope_force = self.total_mass * 9.81 * (self.gradient / 1000)

        traction_force = self.throttle * self.max_traction_force
        brake_force = self.brake * self.max_brake_force

        # Более реалистичное сопротивление движению
        # Основное сопротивление: A + B*v + C*v²
        base_resistance = (
            18000 +  # A - постоянное сопротивление
            2200 * self.speed +  # B - линейное сопротивление
            24 * (self.speed ** 2)  # C - квадратичное сопротивление
        )

        # Погодные факторы
        weather_resistance = base_resistance * (weather.wind_factor - 1.0)

        # Сопротивление от уклона
        slope_resistance = self.total_mass * 9.81 * math.sin(math.radians(self.gradient))

        # Инерционная сила (для ускорения/замедления)
        inertial_force = self.total_mass * self.acceleration

        # Результирующая сила
        net_force = traction_force - brake_force - base_resistance - weather_resistance - slope_resistance

        # Расчет ускорения с учетом инерции
        self.acceleration = net_force / self.total_mass

        # Ограничение ускорения для реализма
        max_accel = 0.85 if self.throttle > 0 else 0.0
        min_accel = -1.2 if self.brake > 0 else -0.3  # естественное замедление
        self.acceleration = max(min_accel, min(self.acceleration, max_accel))

        # Обновление скорости
        new_speed = self.speed + self.acceleration * dt
        self.speed = max(0.0, min(new_speed, self.max_speed_ms))

        # Обновление позиции
        self.position += self.speed * dt

        # Проверка конца маршрута
        if self.position >= self.route_length_m:
            self.position = self.route_length_m
            self.speed = 0.0
            self.acceleration = 0.0

        self.power_used = max(0.0, min(traction_force * self.speed, self.max_power))
        self.current = self.power_used / self.voltage if self.voltage > 1 else 0.0

        # Температура и техническое состояние
        # Моторная температура (более реалистичная модель)
        heat_generation = 0.001 * self.current + 0.005 * (self.power_used / max(self.max_power, 1))
        cooling = 0.02 * (self.motor_temp - 25) + 0.01 * self.speed  # усиленное охлаждение
        self.motor_temp += (heat_generation - cooling) * dt
        self.motor_temp = max(25, min(self.motor_temp, 85))  # реалистичные пределы для электровозов

        # Масляная температура
        oil_heat = 0.0005 * self.current + 0.003 * (self.power_used / max(self.max_power, 1))
        oil_cooling = 0.015 * (self.oil_temp - 22) + 0.005 * self.speed
        self.oil_temp += (oil_heat - oil_cooling) * dt
        self.oil_temp = max(20, min(self.oil_temp, 75))  # реалистичные пределы

        # Масляное давление (зависит от скорости и температуры)
        base_pressure = 4.0
        speed_factor = 0.01 * self.speed
        temp_factor = -0.005 * max(0, self.oil_temp - 60)
        self.oil_pressure = base_pressure + speed_factor + temp_factor
        self.oil_pressure = max(3.0, min(self.oil_pressure, 6.0))  # реалистичные пределы

        # Тормозное давление
        if self.brake > 0:
            self.brake_pressure = 5.0 - 0.3 * self.brake + random.uniform(-0.05, 0.05)
        else:
            self.brake_pressure = 4.8 + random.uniform(-0.02, 0.02)
        self.brake_pressure = max(3.5, min(self.brake_pressure, 5.5))
        
        # Расход топлива (только для тепловозов)
        if "тепловоз" in self.loco_type:
            # Базовый расход + нагрузка + уклон
            base_consumption = 180  # л/ч базовый
            load_factor = self.power_used / max(self.max_power, 1)
            slope_factor = max(0, self.gradient) * 0.02
            lph = base_consumption + load_factor * 600 + slope_factor * 200
            self.fuel_used_l += lph * (dt / 3600)
        elif "электровоз" in self.loco_type:
            # Для электровозов - потребление энергии в кВт·ч
            self.fuel_used_l += (self.power_used / 1000) * (dt / 3600)  # кВт·ч

        # Вибрация и проскальзывание колес
        base_vibration = 0.15
        speed_vibration = 0.025 * self.speed
        throttle_vibration = 0.1 * self.throttle
        brake_vibration = 0.08 * self.brake

        # Проскальзывание колес при разгоне
        if self.throttle > 0.7 and self.speed < 8.0:  # < 30 км/ч
            self.wheel_slip = random.uniform(0.8, 3.0)
            slip_vibration = 0.2 * self.wheel_slip
        else:
            self.wheel_slip = random.uniform(0.0, 0.5)
            slip_vibration = 0.05 * self.wheel_slip

        # Общая вибрация
        self.vibration = base_vibration + speed_vibration + throttle_vibration + brake_vibration + slip_vibration
        self.vibration += random.uniform(-0.05, 0.05)  # случайный шум
        self.vibration = max(0.1, min(self.vibration, 2.0))

        # State mapping
        if self.position >= self.route_length_m and self.speed < 0.3:
            self.state = "ARRIVED"
        elif self.speed < 0.4 and self.brake > 0.3:
            self.state = "STOP"
        elif self.brake > 0.2:
            self.state = "BRAKE"
        elif self.throttle > 0.05:
            self.state = "RUN"
        else:
            self.state = "COAST"
