# Data model

The implemented job pipeline follows a Bronze -> Silver -> Gold progression. Azure collectors store raw files in a private Blob container. For Databricks Free Edition, copy the files into a Unity Catalog volume; the notebooks read from that volume and build Delta tables.

```text
Apify (LinkedIn job search Actor)
    |
    v
Azure Blob Storage
    |
    v
Unity Catalog volume
    |
    v
bronze.linkedin_jobs
    |
    v
silver.it_jobs
    |----------------------|
    v                      v
gold.top_skills     gold.job_market_by_state
```

AMS and Statistik Austria files can also be ingested to Bronze when their collector URLs are configured. Transformations for those datasets are future learning exercises; they do not currently feed the Silver or Gold tables.

## Bronze layer

### `bronze.linkedin_jobs`

One JSON snapshot per source file, with ingestion metadata.

| Column | Type | Description |
|---|---|---|
| `jobs` | array | Job records as returned by the Apify Actor |
| `source` | string | Source identifier |
| `ingested_at` | timestamp | Time Databricks ingested the file |
| `batch_id` | string | Notebook run timestamp |
| `source_file` | string | Input path in the Unity Catalog volume |

### `bronze.ams_jobs` and `bronze.statistik_austria`

Optional CSV inputs. Source columns depend on the configured public dataset. Both tables include `source`, `ingested_at`, `batch_id`, and `source_file`.

## Silver layer

### `silver.it_jobs`

Cleaned and deduplicated job postings. Each source is flattened by its own function in `02_silver_it_jobs.py` (registered in `FLATTENERS`), so adding a source does not change the Silver schema. Widgets filter by country (default `AT`) and drop jobs without a matching role category.

| Column | Type | Description |
|---|---|---|
| `job_id` | string | Job identifier (unique per `source`) |
| `source` | string | Source identifier |
| `job_title`, `company_name`, `location`, `city` | string | Source fields |
| `country_code` | string | Upper-case ISO country code |
| `job_description` | string | Original job description |
| `job_url` | string | Link to the posting |
| `posted_at` | timestamp | Source posting timestamp |
| `posted_date` | date | Posting date |
| `employment_type`, `experience_level`, `workplace_type`, `industries` | string | Source attributes |
| `salary_min`, `salary_max` | double | Salary range, when published |
| `applicants` | integer | Applicant count, when published |
| `job_title_clean`, `location_clean`, `description_clean` | string | Normalized text |
| `company_name_clean` | string | Trimmed company name |
| `is_remote` | boolean | Remote status inferred from source fields |
| `state` | string | Austrian state, from structured location fields or text patterns |
| `role_category` | string | Category derived from the job title (for example Data Engineering, IT Support / Admin) |
| `extracted_skills` | array of strings | Skills matched as whole words in title and description |
| `snapshot_date` | timestamp | Bronze ingestion time of the kept row |

## Gold layer

### `gold.top_skills`

Ranks skills by the number of job postings that mention them.

| Column | Type | Description |
|---|---|---|
| `skill` | string | Skill name |
| `job_count` | long | Number of matching jobs |
| `job_share_pct` | double | Percentage of all Silver jobs that mention the skill |
| `skill_rank` | integer | Rank ordered by job count |

### `gold.skills_by_role`

Ranks skills within each `role_category` (`role_job_count` is the number of jobs in that role).

| Column | Type | Description |
|---|---|---|
| `role_category` | string | Role derived from the job title |
| `skill` | string | Skill name |
| `job_count` | long | Jobs in the role that mention the skill |
| `role_job_count` | long | Jobs in the role |
| `job_share_pct` | double | Share of the role's jobs that mention the skill |
| `skill_rank_in_role` | integer | Rank within the role |

### `gold.jobs_by_role_state`

Job counts per `role_category` and `state`.

### `gold.top_cities` and `gold.top_employers`

Ranked job counts per `city` (with `state`) and per `company_name_clean` (with the number of distinct `role_categories` they hire for).

### `gold.job_market_by_state`

Counts jobs grouped by derived state and remote status.

| Column | Type | Description |
|---|---|---|
| `state` | string | Inferred Austrian state |
| `is_remote` | boolean | Remote status |
| `job_count` | long | Number of jobs in the group |

## Running order

Run the Databricks notebooks in order:

1. `01_bronze_ingest.py` - read files from a Unity Catalog volume and write Bronze tables.
2. `02_silver_it_jobs.py` - flatten, clean, enrich, and deduplicate jobs.
3. `03_gold_market_analytics.py` - create query-ready Gold aggregates.
