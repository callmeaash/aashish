Trade and price data modelled in layers with dbt on DuckDB, tested, and shown in a Streamlit dashboard.

## How the data moves

```flow
Trades, prices (raw) > Staging (dbt) > Intermediate (dbt) > *Marts (performance tables) > Streamlit (dashboard)
Each layer is built from the one before it.
```

## What the models produce

The mart layer has four tables:

- daily profit and loss,
- monthly performance,
- performance per symbol,
- a summary of the whole portfolio.

## How the data is checked

Besides dbt's schema tests, the project has its own checks:

- an exit date always comes after its entry date,
- entry prices are never negative,
- profit and loss figures agree with each other.

## The dashboard

A Streamlit app with several pages reads the mart tables and charts them with Plotly.
