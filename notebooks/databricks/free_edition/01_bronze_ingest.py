# Databricks notebook source
# MAGIC %md
# MAGIC # 01 - Bronze: ingest raw job-market files
# MAGIC
# MAGIC Databricks Free Edition restricts outbound network access. Upload the sample file or downloaded Azure raw files to a Unity Catalog volume, then provide that volume path below.

# COMMAND ----------

# MAGIC %md
# MAGIC ## Select the input volume

# COMMAND ----------

dbutils.widgets.text(
    "raw_volume_path",
    "",
    "Unity Catalog volume path, e.g. /Volumes/main/default/job_market_raw",
)

# COMMAND ----------

raw_volume_path = dbutils.widgets.get("raw_volume_path").strip().rstrip("/")
if not raw_volume_path.startswith("/Volumes/"):
    raise ValueError("Set raw_volume_path to a Unity Catalog /Volumes/... path")

def list_files_recursively(root_path: str) -> list[str]:
    pending = [root_path]
    files = []

    while pending:
        current_path = pending.pop()
        for entry in dbutils.fs.ls(current_path):
            if entry.isDir():
                pending.append(entry.path)
            else:
                files.append(entry.path)

    return sorted(files)


raw_files = list_files_recursively(raw_volume_path)
print(f"Found {len(raw_files)} files under {raw_volume_path}")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Create Bronze tables

# COMMAND ----------

import re
from datetime import datetime, timezone

import pyspark.sql.functions as F

BATCH_ID = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")


def files_under(prefix: str, extension: str) -> list[str]:
    prefix_path = f"/{prefix.strip('/')}/"
    return [
        path
        for path in raw_files
        if prefix_path in path and path.lower().endswith(extension)
    ]


def read_json(files: list[str]):
    return spark.read.option("multiLine", "true").json(files)


def read_csv(files: list[str]):
    df = spark.read.option("header", "true").option("inferSchema", "true").csv(files)
    # Delta rejects spaces and ,;{}()=  in column names.
    return df.toDF(*[re.sub(r"[ ,;{}()\n\t=]+", "_", c).strip("_") for c in df.columns])


def ingest(source, prefix, extension, reader, table, required_any=()):
    """Read raw files under a volume prefix and (re)build one Bronze table.

    The table is rebuilt from all files on every run, so reruns are idempotent.
    Bronze keeps the data as received; cleaning belongs in Silver.
    """
    files = files_under(prefix, extension)
    if not files:
        print(f"{table}: no {extension} files found under '{prefix}', skipped.")
        return

    df = reader(files)
    if required_any and not any(c in df.columns for c in required_any):
        raise ValueError(
            f"{table}: expected one of columns {list(required_any)}, got {df.columns}"
        )

    df = (
        df.select("*", F.col("_metadata.file_path").alias("source_file"))
        .withColumn("ingested_at", F.current_timestamp())
        .withColumn("batch_id", F.lit(BATCH_ID))
        .withColumn("source", F.lit(source))
    )
    df.write.format("delta").mode("overwrite").option(
        "overwriteSchema", "true"
    ).saveAsTable(table)

    row_count = spark.table(table).count()
    if row_count == 0:
        raise ValueError(f"{table} is empty after ingestion")
    print(f"{table} written: {row_count} rows from {len(files)} file(s)")


spark.sql("CREATE SCHEMA IF NOT EXISTS bronze")

ingest(
    "linkedin", "linkedin/jobs", ".json", read_json,
    "bronze.linkedin_jobs", required_any=("jobs",),
)

# COMMAND ----------

ingest("ams", "ams-jobs", ".csv", read_csv, "bronze.ams_jobs")

# COMMAND ----------

ingest(
    "statistik_austria", "statistik-austria", ".csv", read_csv,
    "bronze.statistik_austria",
)
