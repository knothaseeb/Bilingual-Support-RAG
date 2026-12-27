
import hashlib
import sqlite3
import uuid

from pathlib import Path


class DocumentRegistry:
    def __init__(self, database_path="storage/document_registry.db"):
        self.database_path = Path(database_path)

        self.database_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        self._initialize_database()

    def _initialize_database(self):
        with sqlite3.connect(self.database_path) as connection:
            connection.execute("""
                CREATE TABLE IF NOT EXISTS documents (
                    document_id TEXT PRIMARY KEY,
                    file_path TEXT UNIQUE NOT NULL,
                    filename TEXT NOT NULL,
                    content_hash TEXT NOT NULL,
                    version INTEGER NOT NULL,
                    status TEXT NOT NULL DEFAULT 'active',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            columns = {
                row[1]
                for row in connection.execute(
                    "PRAGMA table_info(documents)"
                ).fetchall()
            }

            if "status" not in columns:
                connection.execute("""
                    ALTER TABLE documents
                    ADD COLUMN status TEXT NOT NULL DEFAULT 'active'
                """)

            connection.execute("""
                CREATE INDEX IF NOT EXISTS idx_document_hash
                ON documents(content_hash)
            """)

            connection.execute("""
                CREATE INDEX IF NOT EXISTS idx_document_status
                ON documents(status)
            """)

    def calculate_hash(self, file_path):
        file_hash = hashlib.sha256()

        with open(file_path, "rb") as file:
            for block in iter(
                lambda: file.read(4096),
                b""
            ):
                file_hash.update(block)

        return file_hash.hexdigest()

    def _validate_file(self, file_path):
        file_path = Path(file_path)

        if not file_path.exists():
            raise FileNotFoundError(
                f"Document not found: {file_path}"
            )

        if not file_path.is_file():
            raise ValueError("The provided path is not a file.")

        if file_path.suffix.lower() != ".pdf":
            raise ValueError("The provided file is not a PDF.")

        return file_path

    def inspect_document(self, file_path):
        file_path = self._validate_file(file_path)

        resolved_path = str(file_path.resolve())
        filename = file_path.name
        content_hash = self.calculate_hash(file_path)

        with sqlite3.connect(self.database_path) as connection:
            connection.row_factory = sqlite3.Row

            existing = connection.execute(
                """
                SELECT * FROM documents
                WHERE file_path = ?
                """,
                (resolved_path,)
            ).fetchone()

            if existing:
                if existing["status"] != "active":
                    raise ValueError(
                        "This document is pending deletion. "
                        "Complete its deletion before re-ingesting it."
                    )

                if existing["content_hash"] == content_hash:
                    return {
                        "status": "unchanged",
                        "document_id": existing["document_id"],
                        "filename": filename,
                        "version": existing["version"],
                        "file_path": resolved_path,
                        "content_hash": content_hash
                    }

                duplicate = connection.execute(
                    """
                    SELECT document_id, filename
                    FROM documents
                    WHERE content_hash = ?
                    AND file_path != ?
                    AND status = 'active'
                    """,
                    (content_hash, resolved_path)
                ).fetchone()

                if duplicate:
                    return {
                        "status": "duplicate",
                        "filename": filename,
                        "duplicate_of": duplicate["filename"],
                        "document_id": duplicate["document_id"]
                    }

                return {
                    "status": "updated",
                    "document_id": existing["document_id"],
                    "filename": filename,
                    "version": existing["version"] + 1,
                    "previous_version": existing["version"],
                    "file_path": resolved_path,
                    "content_hash": content_hash
                }

            duplicate = connection.execute(
                """
                SELECT document_id, filename
                FROM documents
                WHERE content_hash = ?
                AND status = 'active'
                """,
                (content_hash,)
            ).fetchone()

            if duplicate:
                return {
                    "status": "duplicate",
                    "filename": filename,
                    "duplicate_of": duplicate["filename"],
                    "document_id": duplicate["document_id"]
                }

            document_id = str(
                uuid.uuid5(
                    uuid.NAMESPACE_URL,
                    resolved_path
                )
            )

            return {
                "status": "new",
                "document_id": document_id,
                "filename": filename,
                "version": 1,
                "file_path": resolved_path,
                "content_hash": content_hash
            }

    def commit_document(self, inspection):
        if inspection["status"] not in {"new", "updated"}:
            raise ValueError(
                "Only new or updated documents can be committed."
            )

        file_path = self._validate_file(
            inspection["file_path"]
        )

        current_hash = self.calculate_hash(file_path)

        if current_hash != inspection["content_hash"]:
            raise ValueError(
                "Document changed after inspection. Inspect it again."
            )

        with sqlite3.connect(self.database_path) as connection:
            connection.row_factory = sqlite3.Row

            existing = connection.execute(
                """
                SELECT * FROM documents
                WHERE file_path = ?
                """,
                (inspection["file_path"],)
            ).fetchone()

            if inspection["status"] == "new":
                if existing:
                    raise ValueError(
                        "Document already exists. Inspect it again."
                    )

                connection.execute(
                    """
                    INSERT INTO documents (
                        document_id,
                        file_path,
                        filename,
                        content_hash,
                        version,
                        status
                    )
                    VALUES (?, ?, ?, ?, ?, 'active')
                    """,
                    (
                        inspection["document_id"],
                        inspection["file_path"],
                        inspection["filename"],
                        inspection["content_hash"],
                        inspection["version"]
                    )
                )

            else:
                if not existing:
                    raise ValueError(
                        "Document no longer exists in the registry."
                    )

                if existing["status"] != "active":
                    raise ValueError(
                        "Document is pending deletion and cannot be updated."
                    )

                if (
                    existing["document_id"] != inspection["document_id"]
                    or existing["version"] != inspection["previous_version"]
                ):
                    raise ValueError(
                        "Document changed since inspection. Inspect it again."
                    )

                connection.execute(
                    """
                    UPDATE documents
                    SET filename = ?,
                        content_hash = ?,
                        version = ?,
                        updated_at = CURRENT_TIMESTAMP
                    WHERE file_path = ?
                    """,
                    (
                        inspection["filename"],
                        inspection["content_hash"],
                        inspection["version"],
                        inspection["file_path"]
                    )
                )

        return {
            "status": "registered",
            "document_id": inspection["document_id"],
            "filename": inspection["filename"],
            "version": inspection["version"]
        }

    def list_documents(self):
        with sqlite3.connect(self.database_path) as connection:
            connection.row_factory = sqlite3.Row

            rows = connection.execute(
                """
                SELECT
                    document_id,
                    filename,
                    version,
                    status,
                    created_at,
                    updated_at
                FROM documents
                ORDER BY created_at DESC
                """
            ).fetchall()

        return [dict(row) for row in rows]

    def get_document(self, document_id):
        if not isinstance(document_id, str) or not document_id.strip():
            raise ValueError("Document ID cannot be empty.")

        with sqlite3.connect(self.database_path) as connection:
            connection.row_factory = sqlite3.Row

            row = connection.execute(
                """
                SELECT
                    document_id,
                    file_path,
                    filename,
                    content_hash,
                    version,
                    status,
                    created_at,
                    updated_at
                FROM documents
                WHERE document_id = ?
                """,
                (document_id,)
            ).fetchone()

        if row is None:
            return None

        return dict(row)

    def get_active_document_versions(self):
        with sqlite3.connect(self.database_path) as connection:
            rows = connection.execute(
                """
                SELECT document_id, version
                FROM documents
                WHERE status = 'active'
                """
            ).fetchall()

        return {
            document_id: version
            for document_id, version in rows
        }

    def mark_document_deleting(self, document_id):
        if not isinstance(document_id, str) or not document_id.strip():
            raise ValueError("Document ID cannot be empty.")

        with sqlite3.connect(self.database_path) as connection:
            connection.row_factory = sqlite3.Row

            existing = connection.execute(
                """
                SELECT document_id, filename, version, status
                FROM documents
                WHERE document_id = ?
                """,
                (document_id,)
            ).fetchone()

            if not existing:
                return {
                    "document_id": document_id,
                    "status": "not_found"
                }

            if existing["status"] == "active":
                connection.execute(
                    """
                    UPDATE documents
                    SET status = 'deleting',
                        updated_at = CURRENT_TIMESTAMP
                    WHERE document_id = ?
                    """,
                    (document_id,)
                )

        return {
            "document_id": document_id,
            "filename": existing["filename"],
            "version": existing["version"],
            "status": "deleting"
        }

    def get_pending_deletions(self):
        with sqlite3.connect(self.database_path) as connection:
            rows = connection.execute(
                """
                SELECT document_id, filename, version
                FROM documents
                WHERE status = 'deleting'
                """
            ).fetchall()

        return [
            {
                "document_id": row[0],
                "filename": row[1],
                "version": row[2]
            }
            for row in rows
        ]

    def delete_document_record(self, document_id):
        if not isinstance(document_id, str) or not document_id.strip():
            raise ValueError("Document ID cannot be empty.")

        with sqlite3.connect(self.database_path) as connection:
            connection.row_factory = sqlite3.Row

            existing = connection.execute(
                """
                SELECT document_id, filename, version, status
                FROM documents
                WHERE document_id = ?
                """,
                (document_id,)
            ).fetchone()

            if not existing:
                return {
                    "document_id": document_id,
                    "status": "not_found"
                }

            if existing["status"] != "deleting":
                raise ValueError(
                    "Document must be marked for deletion first."
                )

            connection.execute(
                """
                DELETE FROM documents
                WHERE document_id = ?
                """,
                (document_id,)
            )

        return {
            "document_id": document_id,
            "filename": existing["filename"],
            "version": existing["version"],
            "status": "deleted"
        }
