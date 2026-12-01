# Databricks notebook source
# MAGIC %md
# MAGIC # 03 - Gold: Austrian IT job market summaries
# MAGIC
# MAGIC Build query-ready Delta tables from the cleaned Silver jobs:
# MAGIC - `gold.job_market_by_state` - jobs by state and remote status
# MAGIC - `gold.top_skills` - most requested skills overall
# MAGIC - `gold.skills_by_role` - most requested skills per role category
# MAGIC - `gold.jobs_by_role_state` - jobs per role category and state
# MAGIC - `gold.top_cities` - cities with the most postings
# MAGIC - `gold.top_employers` - companies with the most postings

# COMMAND ----------

from pyspark.sql import Window
from pyspark.sql import functions as F

silver_df = spark.table("silver.it_jobs")
total_jobs = silver_df.count()
if total_jobs == 0:
    raise ValueError("silver.it_jobs is empty. Run notebook 02 first (or relax its filters).")
print(f"{total_jobs} jobs in silver.it_jobs")

spark.sql("CREATE SCHEMA IF NOT EXISTS gold")


def write_gold(df, table):
    df.write.format("delta").mode("overwrite").option("overwriteSchema", "true").saveAsTable(table)
    print(f"{table}: {spark.table(table).count()} rows")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Job counts by state and remote status

# COMMAND ----------

write_gold(
    silver_df.groupBy("state", "is_remote").agg(F.count("*").alias("job_count")),
    "gold.job_market_by_state",
)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Most frequently requested skills
# MAGIC
# MAGIC `job_share_pct` is the share of all jobs that mention the skill.

# COMMAND ----------

skill_rows = silver_df.select(
    "role_category", F.explode("extracted_skills").alias("skill")
)

overall_rank = Window.orderBy(F.col("job_count").desc(), F.col("skill"))
write_gold(
    skill_rows.groupBy("skill")
    .agg(F.count("*").alias("job_count"))
    .withColumn("job_share_pct", F.round(F.col("job_count") * 100.0 / total_jobs, 1))
    .withColumn("skill_rank", F.dense_rank().over(overall_rank)),
    "gold.top_skills",
)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Skills per role category
# MAGIC
# MAGIC Shows what an IT support, data engineering or business analysis job actually asks for.

# COMMAND ----------

jobs_per_role = silver_df.groupBy("role_category").agg(F.count("*").alias("role_job_count"))
role_rank = Window.partitionBy("role_category").orderBy(F.col("job_count").desc(), F.col("skill"))

write_gold(
    skill_rows.groupBy("role_category", "skill")
    .agg(F.count("*").alias("job_count"))
    .join(jobs_per_role, "role_category")
    .withColumn("job_share_pct", F.round(F.col("job_count") * 100.0 / F.col("role_job_count"), 1))
    .withColumn("skill_rank_in_role", F.dense_rank().over(role_rank))
    .select("role_category", "skill", "job_count", "role_job_count", "job_share_pct", "skill_rank_in_role"),
    "gold.skills_by_role",
)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Jobs by role category and state

# COMMAND ----------

write_gold(
    silver_df.groupBy("role_category", "state").agg(F.count("*").alias("job_count")),
    "gold.jobs_by_role_state",
)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Top cities and employers

# COMMAND ----------

write_gold(
    silver_df.filter(F.col("city").isNotNull())
    .groupBy("city", "state")
    .agg(F.count("*").alias("job_count"))
    .withColumn("city_rank", F.dense_rank().over(Window.orderBy(F.col("job_count").desc()))),
    "gold.top_cities",
)

write_gold(
    silver_df.filter(F.col("company_name_clean").isNotNull())
    .groupBy("company_name_clean")
    .agg(
        F.count("*").alias("job_count"),
        F.countDistinct("role_category").alias("role_categories"),
    )
    .withColumn("employer_rank", F.dense_rank().over(Window.orderBy(F.col("job_count").desc()))),
    "gold.top_employers",
)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Explore the Gold tables

# COMMAND ----------

spark.sql(
    "SELECT state, is_remote, job_count FROM gold.job_market_by_state ORDER BY job_count DESC"
).display()

spark.sql(
    "SELECT skill_rank, skill, job_count, job_share_pct FROM gold.top_skills ORDER BY skill_rank LIMIT 25"
).display()

spark.sql(
    "SELECT role_category, skill_rank_in_role, skill, job_count, job_share_pct "
    "FROM gold.skills_by_role WHERE skill_rank_in_role <= 5 "
    "ORDER BY role_category, skill_rank_in_role"
).display()

spark.sql(
    "SELECT role_category, state, job_count FROM gold.jobs_by_role_state ORDER BY job_count DESC"
).display()

spark.sql("SELECT city_rank, city, state, job_count FROM gold.top_cities ORDER BY city_rank LIMIT 15").display()
spark.sql("SELECT employer_rank, company_name_clean, job_count FROM gold.top_employers ORDER BY employer_rank LIMIT 15").display()
