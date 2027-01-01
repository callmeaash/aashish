A scheduled pipeline that collects daily prices from the Nepal Stock Exchange, computes technical indicators, and loads the result into PostgreSQL.

## How the data moves

```flow
Symbol list (file sensor) > API check (HTTP sensor) > Fetch prices (per symbol) > *Transform (EMA, RSI, MACD) > PostgreSQL (and CSV)
One run of the Airflow job, from the first check to the loaded table.
```

## What each step does

- **Wait for the inputs.** A file sensor waits for the list of symbols, and an HTTP sensor checks that the price API answers. Nothing is fetched until both pass.
- **Fetch.** Open, high, low and close prices are fetched for each symbol.
- **Transform.** The job computes the EMA, RSI and MACD indicators and makes sure every row has the same columns and types.
- **Load.** The result is written to PostgreSQL and to a CSV file.

## How it runs

The job is an Airflow DAG on a schedule. Airflow and PostgreSQL both run in containers, started together with Docker Compose.
