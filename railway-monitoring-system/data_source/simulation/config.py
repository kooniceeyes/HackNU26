from dataclasses import dataclass

TIME_SCALE = 50
PAUSED = False
HISTORY_LIMIT = 240

@dataclass
class WeatherZone:
    start_ratio: float
    end_ratio: float
    wind_factor: float
    temp_factor: float

WEATHER_ZONES = [
    WeatherZone(0.00, 0.18, 1.00, 0.98),
    WeatherZone(0.18, 0.40, 1.04, 1.00),
    WeatherZone(0.40, 0.65, 1.08, 1.02),
    WeatherZone(0.65, 0.86, 1.02, 1.01),
    WeatherZone(0.86, 1.01, 1.06, 1.03),
]

ROUTES = {
    "astana_almaty": {
        "name": "Нурлы жол → Алматы-2",
        "source": "tablo-railways.kz",
        "points": [
            {"name": "Астана (Нурлы Жол)", "lat": 51.1495, "lon": 71.4046, "km": 0},
            {"name": "Караганды", "lat": 49.8060, "lon": 73.0850, "km": 235},
            {"name": "Акадыр", "lat": 48.7740, "lon": 72.8580, "km": 430},
            {"name": "Сары-Шаган", "lat": 46.1190, "lon": 73.6190, "km": 700},
            {"name": "Шу", "lat": 43.5950, "lon": 73.7580, "km": 1025},
            {"name": "Отар", "lat": 43.5340, "lon": 75.2130, "km": 1145},
            {"name": "Алматы-2", "lat": 43.2697, "lon": 76.9406, "km": 1240},
        ],
    },
    "astana_shymkent": {
        "name": "Нурлы жол → Шымкент",
        "source": "tablo-railways.kz",
        "points": [
            {"name": "Астана (Нурлы Жол)", "lat": 51.1495, "lon": 71.4046, "km": 0},
            {"name": "Караганды", "lat": 49.8060, "lon": 73.0850, "km": 235},
            {"name": "Шу", "lat": 43.5950, "lon": 73.7580, "km": 1080},
            {"name": "Тараз", "lat": 42.8980, "lon": 71.3690, "km": 1310},
            {"name": "Тюлькубас", "lat": 42.4360, "lon": 70.2700, "km": 1475},
            {"name": "Шымкент", "lat": 42.3417, "lon": 69.5901, "km": 1585},
        ],
    },
    "astana_kyzylorda": {
        "name": "Нурлы жол → Кызылорда",
        "source": "tablo-railways.kz",
        "points": [
            {"name": "Астана (Нурлы Жол)", "lat": 51.1495, "lon": 71.4046, "km": 0},
            {"name": "Караганды", "lat": 49.8060, "lon": 73.0850, "km": 235},
            {"name": "Жезказган", "lat": 47.8043, "lon": 67.7020, "km": 710},
            {"name": "Саксаульская", "lat": 45.0800, "lon": 62.3300, "km": 1180},
            {"name": "Жосалы", "lat": 45.4870, "lon": 64.0790, "km": 1370},
            {"name": "Кызылорда", "lat": 44.8488, "lon": 65.4823, "km": 1510},
        ],
    },
    "astana_oskemen": {
        "name": "Нурлы жол → Оскемен-1",
        "source": "tablo-railways.kz",
        "points": [
            {"name": "Астана (Нурлы Жол)", "lat": 51.1495, "lon": 71.4046, "km": 0},
            {"name": "Ерейментау", "lat": 51.6200, "lon": 73.1020, "km": 160},
            {"name": "Экибастуз", "lat": 51.7290, "lon": 75.3220, "km": 390},
            {"name": "Семей", "lat": 50.4111, "lon": 80.2275, "km": 780},
            {"name": "Шалабай", "lat": 49.2000, "lon": 81.7000, "km": 930},
            {"name": "Оскемен-1", "lat": 49.9647, "lon": 82.6089, "km": 1115},
        ],
    },
    "astana_semey": {
        "name": "Нурлы жол → Семей",
        "source": "tablo-railways.kz",
        "points": [
            {"name": "Астана (Нурлы Жол)", "lat": 51.1495, "lon": 71.4046, "km": 0},
            {"name": "Сары-Оба", "lat": 51.0300, "lon": 72.0800, "km": 75},
            {"name": "Еркеншилик", "lat": 50.4300, "lon": 73.1000, "km": 215},
            {"name": "Ерейментау", "lat": 51.6200, "lon": 73.1020, "km": 280},
            {"name": "Павлодар", "lat": 52.2873, "lon": 76.9674, "km": 590},
            {"name": "Талды", "lat": 50.8500, "lon": 79.1000, "km": 815},
            {"name": "Семей", "lat": 50.4111, "lon": 80.2275, "km": 930},
        ],
    },
    "astana_borovoe": {
        "name": "Нурлы жол → Курорт-Боровое",
        "source": "tablo-railways.kz",
        "points": [
            {"name": "Астана (Нурлы Жол)", "lat": 51.1495, "lon": 71.4046, "km": 0},
            {"name": "Курорт-Боровое", "lat": 53.0830, "lon": 70.3000, "km": 255},
        ],
    },
    "astana_atbasar": {
        "name": "Нурлы жол → Атбасар",
        "source": "tablo-railways.kz",
        "points": [
            {"name": "Астана (Нурлы Жол)", "lat": 51.1495, "lon": 71.4046, "km": 0},
            {"name": "Атбасар", "lat": 51.8190, "lon": 68.3590, "km": 220},
        ],
    },
    "astana_pavlodar": {
        "name": "Астана-1 → Павлодар",
        "source": "tablo-railways.kz",
        "points": [
            {"name": "Астана-1", "lat": 51.1958, "lon": 71.4093, "km": 0},
            {"name": "Ерейментау", "lat": 51.6200, "lon": 73.1020, "km": 165},
            {"name": "Бозшаколь", "lat": 52.8500, "lon": 75.9800, "km": 360},
            {"name": "Экибастуз I", "lat": 51.7290, "lon": 75.3220, "km": 430},
            {"name": "Павлодар", "lat": 52.2873, "lon": 76.9674, "km": 560},
        ],
    },
    "almaty_astana": {
        "name": "Алматы-2 → Нурлы жол",
        "source": "tablo-railways.kz",
        "points": [
            {"name": "Алматы-2", "lat": 43.2697, "lon": 76.9406, "km": 0},
            {"name": "Отар", "lat": 43.5340, "lon": 75.2130, "km": 95},
            {"name": "Шу", "lat": 43.5950, "lon": 73.7580, "km": 215},
            {"name": "Сары-Шаган", "lat": 46.1190, "lon": 73.6190, "km": 540},
            {"name": "Караганды", "lat": 49.8060, "lon": 73.0850, "km": 1005},
            {"name": "Астана (Нурлы Жол)", "lat": 51.1495, "lon": 71.4046, "km": 1240},
        ],
    },
    "semey_astana": {
        "name": "Семей → Астана-1",
        "source": "tablo-railways.kz",
        "points": [
            {"name": "Семей", "lat": 50.4111, "lon": 80.2275, "km": 0},
            {"name": "Жана-Семей", "lat": 50.4470, "lon": 80.3010, "km": 18},
            {"name": "Аягоз", "lat": 47.9640, "lon": 80.4380, "km": 315},
            {"name": "Караганда", "lat": 49.8060, "lon": 73.0850, "km": 885},
            {"name": "Астана (Нурлы Жол)", "lat": 51.1495, "lon": 71.4046, "km": 1110},
            {"name": "Астана-1", "lat": 51.1958, "lon": 71.4093, "km": 1122},
        ],
    },
}

LOCOMOTIVES = {
    "KZ8A": {
        "name": "KZ8A",
        "type": "Электровоз",
        "route_key": "astana_almaty",
        "loco_mass": 184000,
        "train_mass": 9000000,
        "max_speed_kmh": 120,
        "max_traction_force": 833000,
        "max_brake_force": 620000,
        "max_power": 8800000,
        "nominal_voltage": 25000,
        "base_motor_temp": 35.0,
        "base_oil_temp": 30.0,
    },
    "KZ4AT": {
        "name": "KZ4AT",
        "type": "Пассажирский электровоз",
        "route_key": "astana_shymkent",
        "loco_mass": 200000,
        "train_mass": 7200000,
        "max_speed_kmh": 200,
        "max_traction_force": 620000,
        "max_brake_force": 560000,
        "max_power": 9600000,
        "nominal_voltage": 25000,
        "base_motor_temp": 33.0,
        "base_oil_temp": 29.0,
    },
    "KZ4A": {
        "name": "KZ4A",
        "type": "Электровоз",
        "route_key": "astana_kyzylorda",
        "loco_mass": 196000,
        "train_mass": 7600000,
        "max_speed_kmh": 180,
        "max_traction_force": 650000,
        "max_brake_force": 560000,
        "max_power": 8800000,
        "nominal_voltage": 25000,
        "base_motor_temp": 34.0,
        "base_oil_temp": 29.0,
    },
    "VL80S": {
        "name": "ВЛ80С",
        "type": "Электровоз",
        "route_key": "astana_oskemen",
        "loco_mass": 192000,
        "train_mass": 8500000,
        "max_speed_kmh": 110,
        "max_traction_force": 780000,
        "max_brake_force": 590000,
        "max_power": 6520000,
        "nominal_voltage": 25000,
        "base_motor_temp": 36.0,
        "base_oil_temp": 31.0,
    },
    "TE33A": {
        "name": "TE33A Evolution",
        "type": "Тепловоз",
        "route_key": "astana_semey",
        "loco_mass": 138000,
        "train_mass": 6200000,
        "max_speed_kmh": 120,
        "max_traction_force": 540000,
        "max_brake_force": 520000,
        "max_power": 3356000,
        "nominal_voltage": 1100,
        "base_motor_temp": 42.0,
        "base_oil_temp": 38.0,
    },
    "2TE10M": {
        "name": "2ТЭ10М",
        "type": "Тепловоз",
        "route_key": "astana_borovoe",
        "loco_mass": 276000,
        "train_mass": 9800000,
        "max_speed_kmh": 100,
        "max_traction_force": 980000,
        "max_brake_force": 700000,
        "max_power": 4400000,
        "nominal_voltage": 900,
        "base_motor_temp": 45.0,
        "base_oil_temp": 40.0,
    },
    "TEM2": {
        "name": "ТЭМ2",
        "type": "Маневровый тепловоз",
        "route_key": "astana_atbasar",
        "loco_mass": 120000,
        "train_mass": 2500000,
        "max_speed_kmh": 90,
        "max_traction_force": 380000,
        "max_brake_force": 360000,
        "max_power": 1200000,
        "nominal_voltage": 750,
        "base_motor_temp": 43.0,
        "base_oil_temp": 39.0,
    },
    "ChS4T": {
        "name": "ЧС4Т",
        "type": "Пассажирский электровоз",
        "route_key": "astana_pavlodar",
        "loco_mass": 123000,
        "train_mass": 5600000,
        "max_speed_kmh": 160,
        "max_traction_force": 510000,
        "max_brake_force": 470000,
        "max_power": 5100000,
        "nominal_voltage": 25000,
        "base_motor_temp": 34.0,
        "base_oil_temp": 28.0,
    },
    "M62": {
        "name": "M62",
        "type": "Тепловоз",
        "route_key": "almaty_astana",
        "loco_mass": 116000,
        "train_mass": 5400000,
        "max_speed_kmh": 100,
        "max_traction_force": 390000,
        "max_brake_force": 410000,
        "max_power": 1470000,
        "nominal_voltage": 900,
        "base_motor_temp": 46.0,
        "base_oil_temp": 41.0,
    },
    "TEP70BS": {
        "name": "ТЭП70БС",
        "type": "Пассажирский тепловоз",
        "route_key": "semey_astana",
        "loco_mass": 135000,
        "train_mass": 5000000,
        "max_speed_kmh": 160,
        "max_traction_force": 420000,
        "max_brake_force": 480000,
        "max_power": 2940000,
        "nominal_voltage": 1100,
        "base_motor_temp": 41.0,
        "base_oil_temp": 37.0,
    },
    "KZ4AT": {
        "name": "KZ4AT",
        "type": "Пассажирский электровоз",
        "route_key": "astana_shymkent",
        "loco_mass": 200000,
        "train_mass": 7200000,
        "max_speed_kmh": 200,
        "max_traction_force": 620000,
        "max_brake_force": 560000,
        "max_power": 9600000,
        "nominal_voltage": 25000,
        "base_motor_temp": 33.0,
        "base_oil_temp": 29.0,
    },
    "TE33A": {
        "name": "TE33A Evolution",
        "type": "Тепловоз",
        "route_key": "astana_almaty",
        "loco_mass": 138000,
        "train_mass": 6200000,
        "max_speed_kmh": 120,
        "max_traction_force": 540000,
        "max_brake_force": 520000,
        "max_power": 3356000,
        "nominal_voltage": 1100,
        "base_motor_temp": 42.0,
        "base_oil_temp": 38.0,
    }
}

@dataclass
class WeatherZone:
    start_ratio: float
    end_ratio: float
    wind_factor: float
    temp_factor: float

WEATHER_ZONES = [
    WeatherZone(0.00, 0.18, 1.00, 0.98),
    WeatherZone(0.18, 0.40, 1.04, 1.00),
    WeatherZone(0.40, 0.65, 1.08, 1.02),
    WeatherZone(0.65, 1.01, 1.02, 1.01),
]

def build_shape(points):
    return [[p["lat"], p["lon"]] for p in points]
