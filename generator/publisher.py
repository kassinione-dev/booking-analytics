"""Надёжная публикация сообщений в RabbitMQ."""

import json
import logging
import time
from collections.abc import Callable, Mapping
from contextlib import suppress

import pika
from pika.adapters.blocking_connection import BlockingChannel
from pika.exceptions import AMQPError

from generator.config import Config

logger = logging.getLogger(__name__)


class Publisher:
    """Публикует сообщения и ждёт подтверждения брокера."""

    def __init__(
        self,
        config: Config,
        *,
        connection_factory: Callable[
            [pika.ConnectionParameters], pika.BlockingConnection
        ] = pika.BlockingConnection,
        sleep: Callable[[float], None] = time.sleep,
        base_backoff: float = 0.5,
        max_backoff: float = 30.0,
    ) -> None:
        self._config = config
        self._connection_factory = connection_factory
        self._sleep = sleep
        self._base_backoff = base_backoff
        self._max_backoff = max_backoff
        self._connection: pika.BlockingConnection | None = None
        self._channel: BlockingChannel | None = None

    def connect(self) -> None:
        """Открывает соединение, объявляет очередь и включает confirms."""
        self.close()
        parameters = pika.ConnectionParameters(
            host=self._config.rabbitmq_host,
            port=self._config.rabbitmq_port,
            credentials=pika.PlainCredentials(
                self._config.rabbitmq_user, self._config.rabbitmq_password
            ),
        )
        self._connection = self._connection_factory(parameters)
        channel = self._connection.channel()
        channel.queue_declare(queue=self._config.rabbitmq_queue, durable=True)
        channel.confirm_delivery()
        # Канал сохраняем только после полной настройки
        self._channel = channel

    def publish(self, message: Mapping[str, object]) -> None:
        """Возвращается только после подтверждения; при ошибке повторяет."""
        body = json.dumps(message, ensure_ascii=False).encode()
        properties = pika.BasicProperties(
            delivery_mode=2, content_type="application/json"
        )
        delay = self._base_backoff
        while True:
            try:
                if self._channel is None:
                    self.connect()
                assert self._channel is not None
                self._channel.basic_publish(
                    exchange="",
                    routing_key=self._config.rabbitmq_queue,
                    body=body,
                    properties=properties,
                    mandatory=True,
                )
                return
            except (AMQPError, OSError) as error:
                wait = min(delay, self._max_backoff)
                logger.warning(
                    "Публикация не удалась (%r), повтор через %.1f с", error, wait
                )
                self.close()
                self._sleep(wait)
                delay = min(delay * 2, self._max_backoff)

    def close(self) -> None:
        """Закрывает соединение; повторный вызов безопасен."""
        connection = self._connection
        self._connection = None
        self._channel = None
        if connection is not None and connection.is_open:
            # Сломанное соединение может не закрыться, это не должно мешать retry
            with suppress(AMQPError, OSError):
                connection.close()
