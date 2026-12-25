"""Тесты детерминированных справочников."""

from datetime import timedelta
from decimal import Decimal

from generator.dictionaries import (
    CITIES,
    REGISTERED_FROM,
    REGISTRATION_DAYS,
    RESOURCE_COUNT,
    RESOURCE_TYPES,
    SEGMENTS,
    USER_COUNT,
    generate_resources,
    generate_users,
)
from generator.models import TZ


def test_same_seed_gives_same_result() -> None:
    assert generate_users(42) == generate_users(42)
    assert generate_resources(42) == generate_resources(42)


def test_other_seed_gives_other_result() -> None:
    assert generate_users(42) != generate_users(43)
    assert generate_resources(42) != generate_resources(43)


def test_resources_do_not_affect_users() -> None:
    before = generate_users(42)
    generate_resources(42)
    assert generate_users(42) == before


def test_ids_are_sequential() -> None:
    user_ids = [user.user_id for user in generate_users(42)]
    resource_ids = [resource.resource_id for resource in generate_resources(42)]
    assert user_ids == list(range(1, USER_COUNT + 1))
    assert resource_ids == list(range(1, RESOURCE_COUNT + 1))


def test_registered_at_is_in_range() -> None:
    end = REGISTERED_FROM + timedelta(days=REGISTRATION_DAYS)
    for user in generate_users(42):
        assert user.registered_at.tzinfo == TZ
        assert REGISTERED_FROM <= user.registered_at < end


def test_price_is_decimal_with_two_places() -> None:
    for resource in generate_resources(42):
        assert isinstance(resource.price_per_hour, Decimal)
        assert resource.price_per_hour.as_tuple().exponent == -2


def test_all_categories_are_present() -> None:
    users = generate_users(42)
    resources = generate_resources(42)
    assert {user.city for user in users} == set(CITIES)
    assert {user.segment for user in users} == set(SEGMENTS)
    assert {resource.city for resource in resources} == set(CITIES)
    assert {resource.resource_type for resource in resources} == set(RESOURCE_TYPES)
