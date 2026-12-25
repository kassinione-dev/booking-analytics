# Генератор событий бронирования

Контракт генератора: что он публикует в RabbitMQ, как хранит состояние и как назначает идентификаторы. Схема таблиц и правила консьюмера — в [`DataModel.md`](DataModel.md).

## Роль

Генератор — источник потока: справочники и события жизненного цикла броней. Он публикует сообщения в RabbitMQ (очередь `RABBITMQ_QUEUE`) и **не пишет в ClickHouse**.

Справочники `users` и `resources` статичные: генератор создаёт их один раз и не меняет. При старте они публикуются раньше истории и событий.

## Seed и детерминизм

- Источник детерминированной случайности — `GENERATOR_SEED` (в `.env.example` по умолчанию `42`).
- Глобальный `random` не используется. Для разных частей генератора — раздельные потоки `random.Random`, seed которых детерминированно выводится из `GENERATOR_SEED` и метки потока (например, `sha256(f"{GENERATOR_SEED}:users")`): `users`, `resources`, `events`, `anomalies`.
- Справочники зависят только от `GENERATOR_SEED` и констант кода:
  - списки городов, типов ресурсов, сегментов и имён в коде фиксированы и упорядочены;
  - `user_id` и `resource_id` присваиваются последовательно;
  - `registered_at` считается от фиксированной даты-якоря в `Asia/Vladivostok`, а не от текущего времени; `now()` в справочниках не используется.
- При одном `GENERATOR_SEED` и одном коде строки справочников и их порядок совпадают от запуска к запуску. Изменение интервала, интенсивности, истории или доли аномалий на справочники не влияет.
- Seed не используется для live-идентификаторов `booking_id` (см. ниже).

## Сообщения в RabbitMQ

Очередь `RABBITMQ_QUEUE` объявляется durable. Сообщения публикуются с `delivery_mode=2`.

Каждое сообщение — JSON-объект с полем `kind`:

- `{"kind": "users", "rows": [...]}` — строки справочника пользователей: `user_id`, `name`, `city`, `segment`, `registered_at`;
- `{"kind": "resources", "rows": [...]}` — строки справочника ресурсов: `resource_id`, `name`, `resource_type`, `city`, `price_per_hour`;
- `{"kind": "event", ...}` — событие: только ключи, времена и меры:
  - `booking_id`, `event_type` (`created` / `cancelled` / `completed`);
  - `event_time`, `start_time`;
  - `user_id`, `resource_id`;
  - `duration_h`, `price`.

Денормализованных полей (`user_city`, `user_segment`, `resource_city`, `resource_type`, `list_price_per_hour`) и `lead_time_h` в сообщении нет — их добавляет консьюмер.

Формат значений:

- время — ISO-8601 со смещением `+10:00` (`Asia/Vladivostok`);
- `price` и `price_per_hour` — десятичная строка с двумя знаками после точки (чтобы не терять точность в JSON).

При старте порядок публикации: `users` → `resources` → история (если ещё не отправлена) → live-события.

### Publisher confirms

Публикация идёт с подтверждениями брокера:

- `channel.confirm_delivery()`;
- `basic_publish(..., mandatory=True, properties=BasicProperties(delivery_mode=2))`;
- в `pika` 1.5.x в этом режиме `basic_publish` синхронно ждёт подтверждения и при отказе бросает `NackError` или `UnroutableError`; их и ошибки соединения ловим и повторяем с backoff.

Confirm означает, что брокер принял сообщение (для durable-очереди и persistent-сообщения — сохранил), но не что консьюмер уже вставил его в ClickHouse.

## Состояние генератора

Генератор хранит состояние в named volume `generator_state` в файле `/state/generator.json`:

```json
{
  "history_anchor": "2026-12-25T12:00:00+10:00",
  "history_sent": false,
  "live_id_next": 9223372036854775808
}
```

Запись только атомарная: временный файл в том же каталоге → `flush` + `fsync` → `os.replace`.

- **Первый старт (файла нет):** `history_anchor` = момент старта, `history_sent = false`, `live_id_next = 2^63`. Файл записывается до первой публикации.
- **Рестарт при `history_sent = false`:** используется сохранённый `history_anchor`; история генерируется снова и должна совпасть с прошлой. Уже вставленные события консьюмер отбрасывает как `duplicate`.
- **История:** окно `[history_anchor − GENERATOR_HISTORY_DAYS, history_anchor]`, детерминированно от `GENERATOR_SEED` и `history_anchor`; публикуется батчами.
- **`history_sent = true`** выставляется и атомарно сохраняется только после того, как все сообщения истории подтверждены брокером. При ошибке, Nack, обрыве соединения или падении флаг остаётся `false`, публикация повторяется с backoff.
- **После `history_sent = true`:** история пропускается, генератор пишет только live-события.
- `docker compose down` → `up` без `-v` сохраняет и ClickHouse, и состояние генератора; `down -v` очищает оба volume, и история создаётся заново.

## `booking_id`

`booking_id` — `UInt64`. Старший бит делит пространство имён:

- **История:** старший бит `0`; `booking_id` детерминированно выводится из `GENERATOR_SEED`, `history_anchor` и номера/времени брони. При повторной отправке с тем же anchor идентификаторы совпадают.
- **Live:** старший бит `1`; идентификаторы берутся из персистентного счётчика `live_id_next` (старт с `2^63`), без seed и без привязки к системным часам.

Чтобы не делать запись на каждую бронь, live-диапазон выделяется блоками (например, по 10 000): перед использованием блока генератор атомарно сохраняет `live_id_next = base + block_size`. После падения незанятые ID блока пропускаются и никогда не повторяются.

## Объём работ

- Named volume `generator_state` в `docker-compose.yml` — отдельное изменение общего файла (обсуждается с Амиром).
- Настройки — из env: `RABBITMQ_*`, `GENERATOR_INTERVAL_SEC`, `GENERATOR_INTENSITY`, `GENERATOR_SEED`, `GENERATOR_HISTORY_DAYS`, `GENERATOR_ANOMALY_RATE`, `LOG_LEVEL`.
