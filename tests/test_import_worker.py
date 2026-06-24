from __future__ import annotations

from curve_viewer.core.import_csv import CSV_READ_ENCODINGS
from curve_viewer.ui.import_worker import ImportRequest, ImportWorker


def test_import_request_can_be_created() -> None:
    request = ImportRequest(file_path="sample.csv", file_type="csv")

    assert request.file_path == "sample.csv"
    assert request.file_type == "csv"
    assert request.sheet_name is None
    assert request.csv_encoding_order == CSV_READ_ENCODINGS


def test_import_worker_can_be_constructed_without_starting_thread() -> None:
    request = ImportRequest(file_path="sample.xlsx", file_type="excel", sheet_name=None)
    worker = ImportWorker(request)

    assert worker.request is request
    assert hasattr(worker, "started")
    assert hasattr(worker, "progress")
    assert hasattr(worker, "finished")
    assert hasattr(worker, "failed")
    assert hasattr(worker, "cancelled")

    worker.cancel()
