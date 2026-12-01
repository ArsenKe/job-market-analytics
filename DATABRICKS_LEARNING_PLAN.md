# Databricks and Data Engineering Learning Plan

## Target stack

Learn one end-to-end path rather than switching between cloud providers:

1. Python, SQL, Git, and HTTP/JSON/CSV fundamentals
2. Azure Blob Storage for raw object storage
3. Azure Functions for scheduled ingestion
4. Databricks Free Edition with PySpark, SQL, Delta Lake, and Unity Catalog
5. Terraform for repeatable Azure infrastructure

Use Databricks Free Edition for Spark practice. Its outbound internet access is restricted, so upload input files to a Unity Catalog volume and read them there. See the [Free Edition limitations](https://docs.databricks.com/aws/en/getting-started/free-edition-limitations). Use Azure as a separate optional ingestion exercise; automated Azure-to-Databricks integration requires additional cloud setup beyond this project.

## Roadmap

### Phase 1 - Data engineering foundations (Week 1)

- Practice Python collections, functions, exceptions, JSON, CSV, HTTP requests, and virtual environments.
- Learn SQL `SELECT`, filtering, joins, grouping, and window functions.
- Use Git branches and small, focused commits.
- Deliverable: fetch one public API response and save a timestamped JSON file.

### Phase 2 - Databricks and Spark basics (Week 2)

- Create a Databricks Free Edition workspace and a Unity Catalog volume you can use.
- Upload `data/sample/linkedin/jobs/sample_jobs.json` into the volume under `linkedin/jobs/`.
- Import and run a notebook; explore DataFrames, schemas, transformations, and actions.
- Compare equivalent PySpark DataFrame and Spark SQL queries.
- Set the `raw_volume_path` widget in notebook `01` to `/Volumes/<catalog>/<schema>/<volume>`.
- Deliverable: read the sample JSON file, inspect its schema, filter records, and summarize job counts.

### Phase 3 - Delta Lake and Bronze (Week 3)

- Learn Delta tables, schema enforcement, append/overwrite behavior, and table history.
- Run `01_bronze_ingest.py` against the Unity Catalog volume.
- Inspect the Bronze tables and their ingestion metadata.
- Deliverable: repeatable volume-to-Bronze ingestion with source and ingestion-time columns.

### Phase 4 - Silver transformations (Week 4)

- Flatten nested job records, normalize fields, deduplicate, and handle missing values.
- Practice PySpark functions, regular expressions, and data-quality checks.
- Run `02_silver_it_jobs.py` and inspect the resulting table.
- Deliverable: a documented Silver job table with skills, remote status, and Austrian state.

### Phase 5 - Gold analytics and orchestration (Week 5)

- Run `03_gold_market_analytics.py` to build query-ready aggregates.
- Practice SQL queries and visualizations over Gold tables.
- Learn scheduled jobs, retries, and task dependencies; schedule only after manual runs are reliable.
- Deliverable: skill-demand and state/remote-work summaries.

### Phase 6 - Cloud and portfolio (Week 6)

- Review the Azure Terraform plan and understand each resource before applying it.
- Optionally deploy the collector, verify uploaded blobs, and inspect Function logs.
- For Free Edition, download Azure blobs and upload them to the volume manually.
- Add data-quality checks, setup instructions, and an architecture diagram.
- Set a budget and destroy resources when finished.
- Deliverable: a reproducible repository with a clear cost/security note and a short project demo.

## Working rules

- Start with Databricks notebooks and a few public data files; cloud deployment is optional.
- Understand each command before running it. Terraform `apply` and `destroy` change real resources.
- Keep secrets in local settings or a secret manager, never in notebooks or Git.
- Validate each layer before moving on: raw files, Bronze schema, Silver quality, then Gold metrics.
- Do not add a second cloud, streaming, or machine learning until the batch pipeline is understood.

## Project checkpoints

| Checkpoint | Evidence |
|---|---|
| Ingestion | Timestamped public-data snapshots in Azure Blob Storage |
| Bronze | Source-preserving Delta tables |
| Silver | Clean, deduplicated job records with derived fields |
| Gold | Aggregations that answer concrete market questions |
| Operations | Scheduled collector, logs, setup guide, and documented teardown |
