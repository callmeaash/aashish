Live weather readings for several cities, sent as events through Kafka and saved to PostgreSQL.

## How the data moves

```flow
OpenWeather (API) > Producer (one event per city) > *Kafka (KRaft broker) > Consumer (SQLAlchemy) > PostgreSQL
Each city update travels as its own event.
```

## What each part does

- **Producer.** Reads the current weather for each city from OpenWeather and publishes every city update as a separate Kafka event.
- **Kafka.** A single broker in KRaft mode, so there is no ZooKeeper to run.
- **Consumer.** Reads the events and saves them to PostgreSQL through SQLAlchemy models.

## How it runs

The producer, the consumer, Kafka and the database all start together with Docker Compose.
