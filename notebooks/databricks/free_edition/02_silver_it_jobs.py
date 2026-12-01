# Databricks notebook source
# MAGIC %md
# MAGIC # 02 - Silver: Clean job postings and extract skills
# MAGIC
# MAGIC Goals:
# MAGIC - Flatten each source into one common job schema (currently LinkedIn via Apify)
# MAGIC - Remove duplicate postings, keeping the newest one
# MAGIC - Derive country, Austrian state, remote status and role category
# MAGIC - Extract skills from titles and descriptions
# MAGIC
# MAGIC To add another job source, write a `flatten_<source>` function that returns the
# MAGIC common columns and register it in `FLATTENERS`.

# COMMAND ----------

# MAGIC %md
# MAGIC ## Filter-Widgets

# COMMAND ----------

dbutils.widgets.text("country_code", "AT", "Country code filter (empty = all countries)")
dbutils.widgets.dropdown("keep_other_roles", "no", ["no", "yes"], "Keep jobs without a matching role category")

country_filter = dbutils.widgets.get("country_code").strip().upper()
keep_other_roles = dbutils.widgets.get("keep_other_roles") == "yes"

# COMMAND ----------

# MAGIC %md
# MAGIC ## Skill-Liste (anpassbar)

# COMMAND ----------

# IT skills to look for in job postings (matched as whole words)
SKILL_KEYWORDS = [
    "python", "sql", "spark", "pyspark", "databricks", "aws", "azure",
    "terraform", "kafka", "docker", "kubernetes", "pandas", "numpy",
    "machine learning", "deep learning", "etl", "elt", "data engineering",
    "power bi", "tableau", "looker", "git", "linux", "airflow", "dbt",
    "snowflake", "bigquery", "postgresql", "mysql", "mongodb", "excel",
    "sap", "abap", "java", "scala", "rust", "golang", "javascript", "typescript",
    "react", "angular", "vue", "c#", "csharp", "c++", "dotnet", ".net",
    "devops", "mlops", "ci/cd", "github actions", "gitlab", "jira",
    "hadoop", "hive", "presto", "trino", "data warehouse", "data lake",
    "rest api", "graphql", "oauth", "jwt", "ldap", "active directory",
    "itil", "servicenow", "office 365", "microsoft 365", "intune", "powershell",
]

# First matching rule wins, so order from most to least specific.
ROLE_RULES = [
    ("Data Science / ML", r"data scientist|machine learning|\bml\b|\bai\b|künstliche intelligenz"),
    ("Data Engineering", r"data engineer|\betl\b|big data|dateningenieur"),
    ("Data Analytics / BI", r"data analyst|business intelligence|\bbi\b|reporting|analytics|datenanalyst"),
    ("Business Analysis", r"business analyst|wirtschaftsinformatik|requirements|anforderung|product owner|business consultant"),
    ("SAP / ERP", r"\bsap\b|\berp\b"),
    ("IT Support / Admin", r"support|helpdesk|help desk|service desk|administrator|systemadmin|techniker"),
    ("Software / DevOps / Cloud", r"software|developer|entwickler|devops|cloud|engineer|\bsre\b"),
    ("IT Consulting / Project", r"consultant|berater|projektmanag|project manag|projektleit"),
]

STATE_PATTERNS = {
    # Checked before Wien so "Wiener Neustadt" is not mistaken for Vienna.
    "Niederösterreich": ["niederösterreich", "lower austria", "niederösterr", "wiener neustadt", "st. pölten", "st. poelten", "sankt pölten"],
    "Wien": ["wien", "vienna"],
    "Oberösterreich": ["oberösterreich", "upper austria", "oberösterr", "linz", "wels", "hagenberg"],
    "Steiermark": ["steiermark", "styria", "graz"],
    "Tirol": ["tirol", "tyrol", "innsbruck"],
    "Kärnten": ["kärnten", "carinthia", "klagenfurt", "villach"],
    "Salzburg": ["salzburg"],
    "Vorarlberg": ["vorarlberg", "dornbirn", "bregenz"],
    "Burgenland": ["burgenland", "eisenstadt"],
}

# COMMAND ----------

# MAGIC %md
# MAGIC ## Bronze flatten (eine Funktion pro Quelle)

# COMMAND ----------

import re

from pyspark.sql import Window
from pyspark.sql import functions as F
from pyspark.sql.types import StructType


def has_path(schema, path):
    """True if a dotted path exists in a (nested) schema."""
    data_type = schema
    for part in path.split("."):
        if not isinstance(data_type, StructType) or part not in data_type.fieldNames():
            return False
        data_type = data_type[part].dataType
    return True


def pick(schema, path, alias, dtype="string"):
    """Select a nested field, or a typed null if the inferred schema lacks it."""
    if has_path(schema, path):
        return F.col(path).cast(dtype).alias(alias)
    return F.lit(None).cast(dtype).alias(alias)


def flatten_linkedin(df):
    jobs_df = df.select(
        F.explode("jobs").alias("job"), "ingested_at", "batch_id", "source_file"
    )
    s = jobs_df.schema
    country_code = F.coalesce(
        pick(s, "job.location.parsed.countryCode", "x"),
        pick(s, "job.location.countryCode", "x"),
    )
    return jobs_df.select(
        pick(s, "job.id", "job_id"),
        pick(s, "job.title", "job_title"),
        pick(s, "job.company.name", "company_name"),
        pick(s, "job.location.linkedinText", "location"),
        pick(s, "job.location.parsed.city", "city"),
        pick(s, "job.location.parsed.state", "state_raw"),
        F.upper(country_code).alias("country_code"),
        pick(s, "job.descriptionText", "job_description"),
        pick(s, "job.linkedinUrl", "job_url"),
        pick(s, "job.postedDate", "posted_at", "timestamp"),
        pick(s, "job.employmentType", "employment_type"),
        pick(s, "job.experienceLevel", "experience_level"),
        pick(s, "job.workplaceType", "workplace_type"),
        pick(s, "job.workRemoteAllowed", "work_remote_allowed", "boolean"),
        pick(s, "job.salary.min", "salary_min", "double"),
        pick(s, "job.salary.max", "salary_max", "double"),
        pick(s, "job.industries", "industries"),
        pick(s, "job.applicants", "applicants", "int"),
        "ingested_at",
        "batch_id",
        "source_file",
    ).withColumn("source", F.lit("linkedin"))


# Bronze table -> flatten function. Add new sources here.
FLATTENERS = {"bronze.linkedin_jobs": flatten_linkedin}

flat_frames = [
    flatten(spark.table(table))
    for table, flatten in FLATTENERS.items()
    if spark.catalog.tableExists(table)
]
if not flat_frames:
    raise ValueError("No Bronze job tables found. Run notebook 01 first.")

flat_df = flat_frames[0]
for frame in flat_frames[1:]:
    flat_df = flat_df.unionByName(frame, allowMissingColumns=True)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Deduplizieren (neuester Eintrag gewinnt)

# COMMAND ----------

flat_df = flat_df.filter(F.col("job_id").isNotNull())

latest_per_id = Window.partitionBy("source", "job_id").orderBy(F.col("ingested_at").desc())
deduped_df = (
    flat_df.withColumn("_rn", F.row_number().over(latest_per_id))
    .filter("_rn = 1")
    .drop("_rn")
)

# The same job is often reposted under a new ID: keep the most recent posting.
latest_per_posting = Window.partitionBy(
    F.lower(F.trim("company_name")), F.lower(F.trim("job_title")), F.lower(F.trim("city"))
).orderBy(F.col("posted_at").desc_nulls_last(), F.col("ingested_at").desc())
deduped_df = (
    deduped_df.withColumn("_rn", F.row_number().over(latest_per_posting))
    .filter("_rn = 1")
    .drop("_rn")
)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Bereinigung, Remote, Bundesland, Rolle

# COMMAND ----------

def word_regex(terms):
    return "(?<![a-z0-9äöüß])(" + "|".join(re.escape(t) for t in terms) + ")(?![a-z0-9äöüß])"


silver_df = (
    deduped_df
    .withColumn("job_title_clean", F.lower(F.trim("job_title")))
    .withColumn("company_name_clean", F.trim("company_name"))
    .withColumn("location_clean", F.lower(F.trim("location")))
    .withColumn(
        "description_clean",
        F.lower(F.trim(F.regexp_replace("job_description", "<[^>]+>", " "))),
    )
    .withColumn(
        "is_remote",
        F.coalesce(
            (F.lower("workplace_type") == "remote")
            | F.col("work_remote_allowed")
            | F.col("location").rlike("(?i)remote"),
            F.lit(False),
        ),
    )
    .withColumn("posted_date", F.to_date("posted_at"))
    .withColumn("snapshot_date", F.col("ingested_at"))
)

# State: structured LinkedIn fields first, then text patterns as a fallback.
location_text = F.lower(F.concat_ws(" ", "state_raw", "city", "location"))
state_expr = None
for state_name, patterns in STATE_PATTERNS.items():
    condition = location_text.rlike(word_regex(patterns))
    state_expr = (
        F.when(condition, state_name)
        if state_expr is None
        else state_expr.when(condition, state_name)
    )
state_expr = (
    state_expr.when(F.col("is_remote"), "Remote")
    .when(F.col("country_code") == "AT", "Österreich (unspezifisch)")
    .otherwise("Unbekannt")
)
silver_df = silver_df.withColumn("state", state_expr)

role_expr = None
for role_name, pattern in ROLE_RULES:
    condition = F.col("job_title_clean").rlike(pattern)
    role_expr = (
        F.when(condition, role_name)
        if role_expr is None
        else role_expr.when(condition, role_name)
    )
silver_df = silver_df.withColumn("role_category", role_expr.otherwise("Other"))

# COMMAND ----------

# MAGIC %md
# MAGIC ## Skills extrahieren (Wortgrenzen, ohne UDF)

# COMMAND ----------

skill_text = F.concat_ws(" ", "job_title_clean", "description_clean")
skill_matches = F.array(
    *[
        F.when(skill_text.rlike(word_regex([skill])), F.lit(skill))
        for skill in SKILL_KEYWORDS
    ]
)
silver_df = silver_df.withColumn(
    "extracted_skills",
    F.array_sort(F.filter(skill_matches, lambda skill: skill.isNotNull())),
)

# COMMAND ----------

# MAGIC %md
# MAGIC ## Filter anwenden

# COMMAND ----------

total_rows = silver_df.count()
if country_filter:
    silver_df = silver_df.filter(F.col("country_code") == country_filter)
if not keep_other_roles:
    silver_df = silver_df.filter(F.col("role_category") != "Other")
print(f"{total_rows} deduplicated jobs before filters")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Silver-Tabelle schreiben

# COMMAND ----------

spark.sql("CREATE SCHEMA IF NOT EXISTS silver")

silver_df.write.format("delta").mode("overwrite").option("overwriteSchema", "true").saveAsTable("silver.it_jobs")

print(f"silver.it_jobs geschrieben: {spark.table('silver.it_jobs').count()} Zeilen")

# COMMAND ----------

# MAGIC %md
# MAGIC ## Quick Checks

# COMMAND ----------

spark.sql("SELECT state, count(*) as jobs FROM silver.it_jobs GROUP BY state ORDER BY jobs DESC").display()
spark.sql("SELECT role_category, count(*) as jobs FROM silver.it_jobs GROUP BY role_category ORDER BY jobs DESC").display()
spark.sql("SELECT is_remote, count(*) as jobs FROM silver.it_jobs GROUP BY is_remote").display()
spark.sql("SELECT explode(extracted_skills) as skill, count(*) as jobs FROM silver.it_jobs GROUP BY skill ORDER BY jobs DESC LIMIT 20").display()
