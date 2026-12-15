
from threading import Lock


_progress_data = {}
_progress_lock = Lock()


def update_progress(dataset_id, progress, status, message):
    """Store the latest progress for a dataset."""

    with _progress_lock:
        _progress_data[dataset_id] = {
            "dataset_id": dataset_id,
            "progress": progress,
            "status": status,
            "message": message
        }


def get_progress(dataset_id):
    """Retrieve the latest progress."""

    with _progress_lock:
        return _progress_data.get(dataset_id)
