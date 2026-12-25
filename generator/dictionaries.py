import random
from datetime import datetime, timedelta
from decimal import Decimal

from generator.models import TZ, Resource, User
from generator.rng import derive_seed

USER_COUNT = 150
RESOURCE_COUNT = 40

CITIES = ("Владивосток", "Хабаровск", "Уссурийск")
SEGMENTS = ("individual", "business", "vip")
RESOURCE_TYPES = ("meeting_room", "workspace", "hall", "studio")
TYPE_TITLES = {
    "meeting_room": "Переговорная",
    "workspace": "Рабочее место",
    "hall": "Зал",
    "studio": "Студия",
}

FIRST_NAMES = ("Анна", "Иван", "Мария", "Пётр", "Ольга", "Дмитрий", "Елена", "Сергей")
LAST_NAMES = ("Шевченко", "Черных", "Коваленко", "Седых", "Бондаренко", "Долгих")

BASE_PRICES = {
    "meeting_room": Decimal(1500),
    "workspace": Decimal(600),
    "hall": Decimal(3500),
    "studio": Decimal(2500),
}

REGISTERED_FROM = datetime(2024, 1, 1, tzinfo=TZ)
REGISTRATION_DAYS = 730


def generate_users(seed: int) -> list[User]:
    rng = random.Random(derive_seed(seed, "users"))
    users: list[User] = []
    for i in range(USER_COUNT):
        offset = timedelta(
            days=rng.randrange(REGISTRATION_DAYS),
            hours=rng.randrange(24),
            minutes=rng.randrange(60),
        )
        users.append(
            User(
                user_id=i + 1,
                name=f"{rng.choice(FIRST_NAMES)} {rng.choice(LAST_NAMES)}",
                city=CITIES[i % len(CITIES)],
                segment=SEGMENTS[(i // len(CITIES)) % len(SEGMENTS)],
                registered_at=REGISTERED_FROM + offset,
            )
        )
    return users


def generate_resources(seed: int) -> list[Resource]:
    rng = random.Random(derive_seed(seed, "resources"))
    resources: list[Resource] = []
    for i in range(RESOURCE_COUNT):
        resource_type = RESOURCE_TYPES[i % len(RESOURCE_TYPES)]
        variation = Decimal(rng.randrange(-200, 201, 50))
        price = (BASE_PRICES[resource_type] + variation).quantize(Decimal("0.01"))
        resources.append(
            Resource(
                resource_id=i + 1,
                name=f"{TYPE_TITLES[resource_type]} №{i + 1}",
                resource_type=resource_type,
                city=CITIES[i % len(CITIES)],
                price_per_hour=price,
            )
        )
    return resources


def generate_dictionaries(seed: int) -> tuple[list[User], list[Resource]]:
    return generate_users(seed), generate_resources(seed)
