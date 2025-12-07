import aiofiles, json, os
STORAGE_DIR = "storage/raw_jobs"

async def save_job(job: dict):
    os.makedirs(STORAGE_DIR, exist_ok=True)
    path = os.path.join(STORAGE_DIR, f"{job.get('id','unknown')}.json")
    async with aiofiles.open(path, "w") as f:
        await f.write(json.dumps(job, ensure_ascii=False, indent=2))
