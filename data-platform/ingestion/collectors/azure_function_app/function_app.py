import json
import logging
import os
from datetime import datetime, timezone

import azure.functions as func
import requests
from azure.identity import DefaultAzureCredential
from azure.storage.blob import BlobServiceClient, ContentSettings


app = func.FunctionApp()

STORAGE_ACCOUNT_NAME = os.getenv("STORAGE_ACCOUNT_NAME", "")
RAW_CONTAINER_NAME = os.getenv("RAW_CONTAINER_NAME", "raw")
BLOB_SERVICE_URL = (
    f"https://{STORAGE_ACCOUNT_NAME}.blob.core.windows.net"
    if STORAGE_ACCOUNT_NAME
    else ""
)


def get_blob_service_client() -> BlobServiceClient:
    connection_string = os.getenv("AZURE_STORAGE_CONNECTION_STRING")
    if connection_string:
        return BlobServiceClient.from_connection_string(connection_string)
    if not STORAGE_ACCOUNT_NAME:
        raise RuntimeError("STORAGE_ACCOUNT_NAME is not configured")
    return BlobServiceClient(
        account_url=BLOB_SERVICE_URL,
        credential=DefaultAzureCredential(),
    )


def upload_bytes(data: bytes, prefix: str, filename: str, content_type: str) -> str:
    container = get_blob_service_client().get_container_client(RAW_CONTAINER_NAME)
    timestamp = datetime.now(timezone.utc).strftime("%Y/%m/%d/%Y%m%d_%H%M%S")
    blob_name = f"{prefix}/{timestamp}_{filename}"
    blob = container.get_blob_client(blob_name)
    blob.upload_blob(
        data,
        overwrite=True,
        content_settings=ContentSettings(content_type=content_type),
    )
    return f"{BLOB_SERVICE_URL}/{RAW_CONTAINER_NAME}/{blob_name}"


def fetch_csv(url: str) -> bytes:
    response = requests.get(url, timeout=120)
    response.raise_for_status()
    return response.content


APIFY_BASE_URL = "https://api.apify.com/v2"
LINKEDIN_ACTOR = "harvestapi~linkedin-job-search"


def apify_headers() -> dict:
    token = os.getenv("APIFY_TOKEN", "")
    if not token:
        raise RuntimeError("APIFY_TOKEN is not configured")
    return {"Authorization": f"Bearer {token}"}


def fetch_apify_dataset(dataset_id: str) -> list:
    response = requests.get(
        f"{APIFY_BASE_URL}/datasets/{dataset_id}/items",
        params={"format": "json", "clean": "true"},
        headers=apify_headers(),
        timeout=120,
    )
    response.raise_for_status()
    return response.json()


DEFAULT_LINKEDIN_TITLES = (
    "IT Support,Helpdesk,Systemadministrator,IT Administrator,IT Consultant,"
    "Wirtschaftsinformatiker,Business Analyst,Requirements Engineer,"
    "Product Owner,Projektmanager IT,SAP Consultant,Data Analyst,"
    "BI Entwickler,Business Intelligence Analyst,Data Engineer,"
    "Data Scientist,Machine Learning Engineer,Software Engineer,"
    "DevOps Engineer,Cloud Engineer"
)
# High-demand IT hubs; a few smaller towns with notable tech employers.
DEFAULT_LINKEDIN_LOCATIONS = (
    "Vienna,Graz,Linz,Salzburg,Innsbruck,Klagenfurt,Dornbirn,"
    "St. Pölten,Wels,Hagenberg im Mühlkreis,Villach,Wiener Neustadt"
)


def split_env_list(name: str, default: str) -> list:
    return [v.strip() for v in os.getenv(name, default).split(",") if v.strip()]


def run_linkedin_actor() -> list:
    """Run the Actor once per location (Apify sync calls are limited to 300 s).

    maxItems applies per title and location, so cost grows with
    titles x locations x LINKEDIN_MAX_ITEMS.
    """
    titles = split_env_list("LINKEDIN_JOB_TITLES", DEFAULT_LINKEDIN_TITLES)
    locations = split_env_list("LINKEDIN_LOCATIONS", DEFAULT_LINKEDIN_LOCATIONS)
    max_items = int(os.getenv("LINKEDIN_MAX_ITEMS", "5"))

    jobs_by_id = {}
    for location in locations:
        logging.info("Running LinkedIn Actor for %s", location)
        response = requests.post(
            f"{APIFY_BASE_URL}/actors/{LINKEDIN_ACTOR}/run-sync-get-dataset-items",
            params={"format": "json", "clean": "true"},
            headers=apify_headers(),
            json={
                "jobTitles": titles,
                "locations": [f"{location}, Austria"],
                "maxItems": max_items,
                "sortBy": "date",
            },
            timeout=310,
        )
        response.raise_for_status()
        for job in response.json():
            jobs_by_id[job.get("id") or id(job)] = job
    return list(jobs_by_id.values())


@app.timer_trigger(
    schedule="0 0 6 * * 1",
    arg_name="timer",
    run_on_startup=False,
    use_monitor=True,
)
def collect_linkedin_jobs(timer: func.TimerRequest) -> None:
    """Collect weekly LinkedIn job postings for Austria through Apify.

    If APIFY_DATASET_ID is set, that existing dataset is downloaded (free);
    otherwise the Actor is run, which consumes Apify credits.
    """
    dataset_id = os.getenv("APIFY_DATASET_ID", "")
    jobs = fetch_apify_dataset(dataset_id) if dataset_id else run_linkedin_actor()
    if not isinstance(jobs, list):
        raise ValueError("Apify response did not contain a list of jobs")

    snapshot = {
        "source": "linkedin",
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        "count": len(jobs),
        "jobs": jobs,
    }
    uri = upload_bytes(
        json.dumps(snapshot, ensure_ascii=False).encode("utf-8"),
        prefix="linkedin/jobs",
        filename="jobs.json",
        content_type="application/json",
    )
    logging.info("Uploaded %s LinkedIn jobs to %s", len(jobs), uri)


@app.timer_trigger(
    schedule="0 0 7 1 * *",
    arg_name="timer",
    run_on_startup=False,
    use_monitor=True,
)
def collect_ams_jobs(timer: func.TimerRequest) -> None:
    """Collect the monthly AMS CSV when a direct download URL is configured."""
    url = os.getenv("AMS_JOBS_URL", "")
    if not url:
        logging.info("AMS_JOBS_URL is not configured; skipping AMS collection")
        return

    content = fetch_csv(url)
    uri = upload_bytes(
        content,
        prefix="ams-jobs",
        filename="ams_jobs.csv",
        content_type="text/csv",
    )
    logging.info("Uploaded AMS CSV (%s bytes) to %s", len(content), uri)


@app.timer_trigger(
    schedule="0 0 5 * * *",
    arg_name="timer",
    run_on_startup=False,
    use_monitor=True,
)
def collect_statistik_austria(timer: func.TimerRequest) -> None:
    """Collect configured public Statistik Austria CSV datasets daily."""
    datasets = {
        "population": os.getenv(
            "STATISTIK_POPULATION_URL",
            "https://data.statistik.gv.at/data/OGD_f1197_Bev_Jahresdurchschn_1_BevKernach_Geschl_Bundeslaender.csv",
        ),
        "it_employment": os.getenv("STATISTIK_IT_EMPLOYMENT_URL", ""),
        "income": os.getenv("STATISTIK_INCOME_URL", ""),
    }

    uploaded = 0
    for name, url in datasets.items():
        if not url:
            logging.info("No URL configured for Statistik Austria dataset %s", name)
            continue
        content = fetch_csv(url)
        uri = upload_bytes(
            content,
            prefix=f"statistik-austria/{name}",
            filename=f"{name}.csv",
            content_type="text/csv",
        )
        uploaded += 1
        logging.info("Uploaded Statistik Austria dataset %s to %s", name, uri)

    if uploaded == 0:
        logging.warning("No Statistik Austria datasets were configured")
