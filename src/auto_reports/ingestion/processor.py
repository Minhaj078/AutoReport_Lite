
# from pathlib import Path
# from typing import Any
# from concurrent.futures import ThreadPoolExecutor

# from pydantic import ValidationError

# from auto_reports.ingestion.models import SalesRecord

# from auto_reports.ingestion.parsers.csv_parser import CSVParser
# from auto_reports.ingestion.parsers.json_parser import JSONParser
# from auto_reports.ingestion.parsers.excel_parser import ExcelParser


# class IngestionProcessor:

#     def __init__(self):

#         self.parsers = {
#             ".csv": CSVParser(),
#             ".json": JSONParser(),
#             ".xlsx": ExcelParser()
#         }

#     def process_file(self, file_path: Path) -> dict[str, Any]:

#         result = {
#             "file": file_path.name,
#             "valid_records": [],
#             "errors": [],
#             "valid_count": 0,
#             "invalid_count": 0
#         }

#         parser = self.parsers.get(file_path.suffix.lower())

#         # Check file format
#         if parser is None:
#             result["invalid_count"] = 1

#             result["errors"].append({
#                 "file": file_path.name,
#                 "row": None,
#                 "reason": "Unsupported file format"
#             })

#             return result

#         try:
#             for raw_record in parser.parse(file_path):

#                 row_number = raw_record.pop("_source_row", None)
#                 sheet_name = raw_record.pop("_source_sheet", None)

#                 try:
#                     record = SalesRecord.model_validate(raw_record)

#                     result["valid_records"].append(record)
#                     result["valid_count"] += 1

#                 except ValidationError as error:

#                     result["invalid_count"] += 1

#                     error_details = {
#                         "file": file_path.name,
#                         "row": row_number,
#                         "reason": error.errors(
#                             include_url=False
#                         )
#                     }

#                     if sheet_name:
#                         error_details["sheet"] = sheet_name

#                     result["errors"].append(error_details)

#         except Exception as error:

#             # File-level failure: discard partial results
#             result["valid_records"] = []
#             result["valid_count"] = 0
#             result["invalid_count"] = 0
#             result["errors"] = []

#             result["errors"].append({
#                 "file": file_path.name,
#                 "row": None,
#                 "reason": str(error),
#                 "type": "file_error"
#             })

#         return result

#     # Process multiple files concurrently
#     def process_files(
#         self,
#         file_paths: list[Path],
#         max_workers: int = 3
#     ) -> list[dict[str, Any]]:

#         with ThreadPoolExecutor(max_workers=max_workers) as executor:

#             results = executor.map(
#                 self.process_file,
#                 file_paths
#             )

#             return list(results)



from pathlib import Path
from typing import Any
from concurrent.futures import ThreadPoolExecutor
import logging
import time

from pydantic import ValidationError

from auto_reports.ingestion.models import SalesRecord

from auto_reports.ingestion.parsers.csv_parser import CSVParser
from auto_reports.ingestion.parsers.json_parser import JSONParser
from auto_reports.ingestion.parsers.excel_parser import ExcelParser


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)

logger = logging.getLogger(__name__)


class IngestionProcessor:

    def __init__(self):

        self.parsers = {
            ".csv": CSVParser(),
            ".json": JSONParser(),
            ".xlsx": ExcelParser()
        }

    def _get_client(self, file_path: Path) -> str:

        filename = file_path.name.lower()

        if filename.startswith("northwind"):
            return "Northwind"

        if filename.startswith("kaveri"):
            return "Kaveri"

        return "Unknown"

    def _log_result(self, result: dict, client: str, duration: float):

        log_method = logger.error if result["file_error"] else logger.info

        log_method(
            "file=%s | client=%s | valid_rows=%d | "
            "invalid_rows=%d | duration=%.3fs",
            result["file"],
            client,
            result["valid_count"],
            result["invalid_count"],
            duration
        )

    def process_file(self, file_path: Path) -> dict[str, Any]:

        start_time = time.perf_counter()
        client = self._get_client(file_path)

        result = {
            "file": file_path.name,
            "valid_records": [],
            "errors": [],
            "valid_count": 0,
            "invalid_count": 0,
            "file_error": False
        }

        parser = self.parsers.get(file_path.suffix.lower())

        if parser is None:

            result["invalid_count"] = 1

            result["errors"].append({
                "file": file_path.name,
                "row": None,
                "reason": "Unsupported file format"
            })

            result["file_error"] = True

        else:

            try:
                for raw_record in parser.parse(file_path):

                    row_number = raw_record.pop("_source_row", None)
                    sheet_name = raw_record.pop("_source_sheet", None)

                    try:
                        record = SalesRecord.model_validate(raw_record)

                        result["valid_records"].append(record)
                        result["valid_count"] += 1

                    except ValidationError as error:

                        result["invalid_count"] += 1

                        error_details = {
                            "file": file_path.name,
                            "row": row_number,
                            "reason": error.errors(include_url=False)
                        }

                        if sheet_name:
                            error_details["sheet"] = sheet_name

                        result["errors"].append(error_details)

            except Exception as error:

                # File-level failure: discard partial results
                result["valid_records"] = []
                result["valid_count"] = 0
                result["invalid_count"] = 0
                result["errors"] = []

                result["errors"].append({
                    "file": file_path.name,
                    "row": None,
                    "reason": str(error),
                    "type": "file_error"
                })

                result["file_error"] = True

        duration = time.perf_counter() - start_time

        # One structured summary log per file
        self._log_result(result, client, duration)

        return result

    def process_files(
        self,
        file_paths: list[Path],
        max_workers: int = 3
    ) -> list[dict[str, Any]]:

        if max_workers < 1:
            raise ValueError("max_workers must be at least 1")

        with ThreadPoolExecutor(max_workers=max_workers) as executor:

            results = executor.map(
                self.process_file,
                file_paths
            )

            return list(results)
