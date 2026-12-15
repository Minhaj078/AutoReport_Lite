
from pathlib import Path
from uuid import uuid4
from fastapi import Depends, HTTPException

import asyncio
import json

from fastapi.responses import StreamingResponse

from auto_reports.api.services.progress import get_progress

from auto_reports.api.dependencies import get_current_client

from auto_reports.database.connection import get_connection


from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    File,
    HTTPException,
    UploadFile,
    status
)

from auto_reports.api.dependencies import get_current_client
from auto_reports.api.services.dataset_service import DatasetService


router = APIRouter(prefix="/datasets", tags=["Datasets"])

service = DatasetService()

MAX_BYTES = 5 * 1024 * 1024

ALLOWED_EXTENSIONS = {".csv", ".json", ".xlsx"}


@router.post("", status_code=status.HTTP_202_ACCEPTED)
async def upload_dataset(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    client=Depends(get_current_client)
):

    filename = Path(file.filename or "").name
    extension = Path(filename).suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=415,
            detail="Only CSV, JSON and XLSX files are supported"
        )

    RAW_DIR = Path("data/raw")
    RAW_DIR.mkdir(parents=True, exist_ok=True)

    # Never trust the original filename as a storage path.
    safe_path = RAW_DIR / f"{uuid4().hex}{extension}"

    size = 0

    try:
        with safe_path.open("wb") as destination:

            while chunk := await file.read(64 * 1024):

                size += len(chunk)

                if size > MAX_BYTES:
                    raise HTTPException(
                        status_code=413,
                        detail="File exceeds the 5 MB limit"
                    )

                destination.write(chunk)

        if size == 0:
            raise HTTPException(
                status_code=400,
                detail="Uploaded file is empty"
            )

        result = service.create_dataset(
            client["client_id"],
            filename,
            safe_path
        )

        if result["duplicate"]:
            safe_path.unlink(missing_ok=True)

            return {
                "dataset_id": result["dataset_id"],
                "status": "duplicate",
                "message": "This file has already been uploaded"
            }
            update_progress(
            result["dataset_id"],
            0,
            "pending",
            "Dataset queued for processing"
        )

        background_tasks.add_task(
            service.process_dataset,
            result["dataset_id"],
            client["client_id"],
            safe_path
        )

        return {
            "dataset_id": result["dataset_id"],
            "status": "pending",
            "message": "Dataset accepted for background processing"
        }

    except Exception:
        safe_path.unlink(missing_ok=True)
        raise

    finally:
        await file.close()




@router.get("/{dataset_id}")
def get_dataset_status(
    dataset_id: int,
    client=Depends(get_current_client)
):
    query = """
        SELECT
            dataset_id,
            file_name,
            status,
            valid_rows,
            invalid_rows,
            uploaded_at,
            processed_at
        FROM datasets
        WHERE dataset_id = %s
        AND client_id = %s;
    """

    with get_connection() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                query,
                (dataset_id, client["client_id"])
            )

            result = cursor.fetchone()

    if result is None:
        raise HTTPException(
            status_code=404,
            detail="Dataset not found"
        )

    return {
        "dataset_id": result[0],
        "file_name": result[1],
        "status": result[2],
        "valid_rows": result[3],
        "invalid_rows": result[4],
        "uploaded_at": result[5],
        "processed_at": result[6]
    }


@router.get("/{dataset_id}/progress")
async def dataset_progress(
    dataset_id: int,
    client=Depends(get_current_client)
):

    # Verify dataset belongs to authenticated client
    with get_connection() as conn:
        with conn.cursor() as cursor:

            cursor.execute(
                """
                SELECT status
                FROM datasets
                WHERE dataset_id = %s
                AND client_id = %s
                """,
                (dataset_id, client["client_id"])
            )

            dataset = cursor.fetchone()

    if dataset is None:
        raise HTTPException(
            status_code=404,
            detail="Dataset not found"
        )

    async def event_stream():

        while True:

            progress = get_progress(dataset_id)

            # Fallback for datasets processed before SSE
            if progress is None:

                db_status = dataset[0]

                if db_status == "completed":
                    progress = {
                        "dataset_id": dataset_id,
                        "progress": 100,
                        "status": "completed",
                        "message": "Processing already completed"
                    }

                elif db_status == "failed":
                    progress = {
                        "dataset_id": dataset_id,
                        "progress": 100,
                        "status": "failed",
                        "message": "Processing failed"
                    }

                else:
                    progress = {
                        "dataset_id": dataset_id,
                        "progress": 0,
                        "status": db_status,
                        "message": "Waiting for processing"
                    }

            event_name = (
                progress["status"]
                if progress["status"] in ("completed", "failed")
                else "progress"
            )

            yield (
                f"event: {event_name}\n"
                f"data: {json.dumps(progress)}\n\n"
            )

            if progress["status"] in ("completed", "failed"):
                break

            await asyncio.sleep(1)

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no"
        }
    )
