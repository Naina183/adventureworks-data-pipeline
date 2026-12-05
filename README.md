# AdventureWorks Data Lakehouse

An ETL project that combines online and store sales, customer sentiment, and website interactions for product performance analysis.

- The Python data lake pipeline processes offline and unstructured inputs through Bronze, Silver, and Gold layers.
- The PostgreSQL warehouse combines AdventureWorks sales with curated data from the lake.
- The Tableau dashboards use CSV exports from the warehouse to visualize sales and customer engagement.

## Team project and my contributions

This was a group final project. My contributions were writing scripts to generate synthetic data, building the data lake, and helping write the final report.

## Tableau dashboards

### Sales Performance

![Sales Performance dashboard](docs/dashboard/sales-performance.png)

### Sentiment and Interaction

![Sentiment and Interaction dashboard](docs/dashboard/sentiment-and-interaction.png)

## Project files

- [Data lake pipeline](datalake/datalake_project_pkg/)
- [Data warehouse ETL](etl_datalake/dwh_etl/)
- [Warehouse validation queries](etl_datalake/99_validation_queries.sql)

Set `PGHOST`, `PGPORT`, `PGDATABASE`, `PGUSER`, and `PGPASSWORD` for your local PostgreSQL instance. Use the warehouse ETL documentation for setup details. Run `export_dwh_to_csv.py` from the warehouse ETL directory to regenerate the CSVs for Tableau.
