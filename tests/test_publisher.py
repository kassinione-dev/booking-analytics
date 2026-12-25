"""Тесты паблишера без настоящего RabbitMQ."""

import json
from unittest.mock import MagicMock

from pika.exceptions import AMQPConnectionError, NackError

from generator.config import Config
from generator.publisher import Publisher

CONFIG = Config(
    rabbitmq_host="rabbitmq",
    rabbitmq_port=5672,
    rabbitmq_user="user",
    rabbitmq_password="secret",
    rabbitmq_queue="events",
    interval_sec=1.0,
    intensity=1.0,
    seed=42,
    history_days=30,
    anomaly_rate=0.01,
    log_level="INFO",
)


def test_publish_uses_confirms_and_persistence() -> None:
    connection = MagicMock()
    channel = connection.channel.return_value
    publisher = Publisher(CONFIG, connection_factory=lambda _: connection)

    publisher.publish({"kind": "event", "city": "Уссурийск"})

    channel.queue_declare.assert_called_once_with(queue="events", durable=True)
    channel.confirm_delivery.assert_called_once_with()
    kwargs = channel.basic_publish.call_args.kwargs
    assert kwargs["mandatory"] is True
    assert kwargs["routing_key"] == "events"
    assert kwargs["properties"].delivery_mode == 2
    assert json.loads(kwargs["body"]) == {"kind": "event", "city": "Уссурийск"}


def test_nack_is_retried_on_new_connection() -> None:
    broken, healthy = MagicMock(), MagicMock()
    broken.channel.return_value.basic_publish.side_effect = NackError([])
    factory = MagicMock(side_effect=[broken, healthy])
    sleep = MagicMock()

    Publisher(CONFIG, connection_factory=factory, sleep=sleep).publish({"a": 1})

    sleep.assert_called_once_with(0.5)
    broken.close.assert_called_once_with()
    healthy.channel.return_value.basic_publish.assert_called_once()


def test_backoff_grows_up_to_limit() -> None:
    error = AMQPConnectionError()
    factory = MagicMock(side_effect=[error, error, error, error, MagicMock()])
    sleep = MagicMock()

    Publisher(
        CONFIG,
        connection_factory=factory,
        sleep=sleep,
        base_backoff=1.0,
        max_backoff=4.0,
    ).publish({"a": 1})

    assert [c.args[0] for c in sleep.call_args_list] == [1.0, 2.0, 4.0, 4.0]


def test_close_twice_is_safe() -> None:
    connection = MagicMock()
    publisher = Publisher(CONFIG, connection_factory=lambda _: connection)
    publisher.connect()

    publisher.close()
    publisher.close()

    connection.close.assert_called_once_with()
