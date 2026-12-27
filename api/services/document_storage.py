
import os
import re
import uuid

from pathlib import Path
from starlette.concurrency import run_in_threadpool


class DocumentStorage:
    MAX_FILE_SIZE = 10 * 1024 * 1024
    READ_CHUNK_SIZE = 1024 * 1024

    SUCCESS_STATUSES = {
        "success",
        "success_cleanup_pending",
        "unchanged"
    }

    def __init__(self, storage_path="storage/documents"):
        self.storage_path = Path(storage_path).resolve()

        self.storage_path.mkdir(
            parents=True,
            exist_ok=True
        )

    def _sanitize_filename(self, filename):
        if not filename or not filename.strip():
            raise ValueError("A filename is required.")

        filename = filename.replace("\\", "/")
        filename = filename.split("/")[-1]

        filename = re.sub(
            r'[<>:"|?*\x00-\x1f]',
            "_",
            filename
        )

        filename = filename.strip(" .")

        if not filename:
            raise ValueError("Invalid filename.")

        if Path(filename).suffix.lower() != ".pdf":
            raise ValueError("Only PDF files are accepted.")

        return filename

    async def _stage_upload(self, upload_file, staging_path):
        total_size = 0
        header = bytearray()

        with open(staging_path, "wb") as staged_file:
            while True:
                chunk = await upload_file.read(
                    self.READ_CHUNK_SIZE
                )

                if not chunk:
                    break

                total_size += len(chunk)

                if total_size > self.MAX_FILE_SIZE:
                    raise ValueError(
                        "PDF exceeds the maximum allowed size of 10 MB."
                    )

                if len(header) < 5:
                    header.extend(
                        chunk[:5 - len(header)]
                    )

                staged_file.write(chunk)

        if total_size == 0:
            raise ValueError("The uploaded file is empty.")

        if bytes(header[:5]) != b"%PDF-":
            raise ValueError(
                "The uploaded file does not contain a valid PDF signature."
            )

    def _restore_previous_file(
        self,
        target_path,
        backup_path,
        had_previous_file
    ):
        if had_previous_file:
            os.replace(
                backup_path,
                target_path
            )
        else:
            target_path.unlink(missing_ok=True)

    async def upload_and_ingest(self, upload_file, pipeline):
        filename = self._sanitize_filename(
            upload_file.filename
        )

        target_path = self.storage_path / filename

        operation_id = uuid.uuid4().hex

        staging_path = (
            self.storage_path /
            f".{operation_id}.upload"
        )

        backup_path = (
            self.storage_path /
            f".{operation_id}.backup"
        )

        had_previous_file = target_path.exists()
        ingestion_committed = False

        try:
            await self._stage_upload(
                upload_file,
                staging_path
            )

            if had_previous_file:
                os.replace(
                    target_path,
                    backup_path
                )

            os.replace(
                staging_path,
                target_path
            )

            try:
                result = await run_in_threadpool(
                    pipeline.ingest_pdf,
                    target_path
                )

            except Exception:
                self._restore_previous_file(
                    target_path,
                    backup_path,
                    had_previous_file
                )
                raise

            if result.get("status") == "duplicate":
                self._restore_previous_file(
                    target_path,
                    backup_path,
                    had_previous_file
                )

                return result

            if result.get("status") not in self.SUCCESS_STATUSES:
                self._restore_previous_file(
                    target_path,
                    backup_path,
                    had_previous_file
                )

                raise RuntimeError(
                    "Document ingestion returned an unexpected status."
                )

            # The registry and vector store now accept this version.
            # Never restore the old file after this point.
            ingestion_committed = True

            try:
                backup_path.unlink(missing_ok=True)
            except OSError:
                # Keep the backup for manual cleanup.
                # Do not roll back a successfully ingested document.
                pass

            return result

        except Exception as exc:
            if not ingestion_committed and backup_path.exists():
                try:
                    self._restore_previous_file(
                        target_path,
                        backup_path,
                        had_previous_file
                    )
                except Exception as rollback_error:
                    raise RuntimeError(
                        "Upload failed and the previous document "
                        "could not be restored. Manual recovery is required."
                    ) from rollback_error

            raise

        finally:
            staging_path.unlink(missing_ok=True)
