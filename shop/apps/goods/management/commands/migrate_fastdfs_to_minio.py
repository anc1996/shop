"""Copy Django FileField objects from FastDFS to an S3-compatible MinIO bucket.

The command is deliberately independent of Django's configured default storage.  It
reads the database value, downloads the object from FastDFS over HTTP, and uploads
it to MinIO using boto3.  This lets the migration run while the application still
uses FastDFS and makes a failed run safe to retry.

Examples::

    # Inventory only (no boto3 credentials or writes required)
    python manage.py migrate_fastdfs_to_minio --dry-run

    # Copy all objects and write a JSONL report
    python manage.py migrate_fastdfs_to_minio --execute --secret-key "$MINIO_SECRET_KEY"

    # Re-check objects already copied by a previous run
    python manage.py migrate_fastdfs_to_minio --verify-only --secret-key "$MINIO_SECRET_KEY"

    # After validation, change DB values to ``legacy/group1/...`` so a storage
    # backend with ``AWS_LOCATION=media`` resolves them to ``media/legacy/...``.
    python manage.py migrate_fastdfs_to_minio --execute --rewrite-db --secret-key "$MINIO_SECRET_KEY"

The report contains one record per database reference.  A target key is always
``<prefix>/legacy/<fastdfs-key>`` (or ``<prefix>/<fastdfs-key>`` when the supplied
prefix already ends in ``legacy``), preserving the original FastDFS identifier.
FastDFS source objects are never deleted by this command.  Database rewriting is
opt-in and only occurs after an actual target body hash/size check.
"""

from __future__ import annotations

import hashlib
import json
import mimetypes
import os
import posixpath
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable, Optional
from urllib.parse import unquote, urljoin, urlsplit

import requests
from django.apps import apps
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db.models import FileField


class Command(BaseCommand):
    help = "Inventory and copy database-referenced FastDFS files to MinIO."

    def add_arguments(self, parser):
        mode = parser.add_mutually_exclusive_group()
        mode.add_argument(
            "--dry-run",
            action="store_true",
            help="Inventory source references without downloading or uploading.",
        )
        mode.add_argument(
            "--execute",
            action="store_true",
            help="Download source files and upload them to MinIO.",
        )
        mode.add_argument(
            "--verify-only",
            action="store_true",
            help="Only verify that each MinIO object exists and matches its checksum metadata.",
        )
        parser.add_argument(
            "--report",
            help="JSONL report path (default: logs/fastdfs-minio-<timestamp>.jsonl).",
        )
        parser.add_argument(
            "--source-base-url",
            help="FastDFS HTTP base URL (default: FDFS_BASE_URL setting).",
        )
        parser.add_argument("--endpoint", help="MinIO S3 endpoint (default: MINIO_ENDPOINT).")
        parser.add_argument("--bucket", help="MinIO bucket (default: MINIO_BUCKET).")
        parser.add_argument("--access-key", help="MinIO access key (default: MINIO_ACCESS_KEY).")
        parser.add_argument("--secret-key", help="MinIO secret key (default: MINIO_SECRET_KEY).")
        parser.add_argument(
            "--prefix",
            default="media/legacy",
            help="Destination key prefix (default: media/legacy).",
        )
        parser.add_argument(
            "--model",
            action="append",
            dest="models",
            help="Restrict to an app model label, e.g. goods.SKU (repeatable).",
        )
        parser.add_argument("--limit", type=int, help="Process at most N references.")
        parser.add_argument(
            "--retries", type=int, default=3, help="Attempts per HTTP/S3 operation (default: 3)."
        )
        parser.add_argument(
            "--timeout", type=float, default=30, help="HTTP connect/read timeout in seconds."
        )
        parser.add_argument(
            "--force",
            action="store_true",
            help="Overwrite an existing target even when its stored checksum matches.",
        )
        parser.add_argument(
            "--rewrite-db",
            action="store_true",
            help="After target verification, rewrite DB values to the relative legacy/<key> name.",
        )
        parser.add_argument(
            "--db-prefix",
            default="legacy",
            help="Prefix for rewritten DB names (default: legacy).",
        )

    def handle(self, *args, **options):
        execute = bool(options["execute"])
        verify_only = bool(options["verify_only"])
        # No mode means safe inventory-only operation.
        dry_run = bool(options["dry_run"] or (not execute and not verify_only))
        if options["retries"] < 1:
            raise CommandError("--retries must be at least 1")
        if options["limit"] is not None and options["limit"] < 1:
            raise CommandError("--limit must be at least 1")
        if options["rewrite_db"] and not execute:
            raise CommandError("--rewrite-db requires --execute")
        db_prefix = self._clean_prefix(options["db_prefix"])
        if options["rewrite_db"] and not db_prefix:
            raise CommandError("--db-prefix cannot be empty when --rewrite-db is enabled")

        report_path = self._report_path(options.get("report"))
        report_path.parent.mkdir(parents=True, exist_ok=True)
        source_base = self._setting(options.get("source_base_url"), "FDFS_BASE_URL", "")
        if not source_base and execute:
            raise CommandError("FastDFS base URL is required; set FDFS_BASE_URL or --source-base-url")
        source_base = source_base.rstrip("/") + "/" if source_base else ""

        destination = None
        if execute or verify_only:
            destination = self._destination(options)

        models = self._models(options.get("models"))
        session = requests.Session()
        counters = {"references": 0, "empty": 0, "copied": 0, "skipped": 0, "verified": 0, "errors": 0}
        with report_path.open("w", encoding="utf-8") as report:
            for model, field in self._file_fields(models):
                queryset = model.objects.order_by(model._meta.pk.name).values_list(
                    model._meta.pk.name, field.attname
                )
                for object_id, raw_name in queryset.iterator(chunk_size=200):
                    if options["limit"] is not None and counters["references"] >= options["limit"]:
                        break
                    counters["references"] += 1
                    record = self._base_record(model, field, object_id, raw_name)
                    if not raw_name:
                        counters["empty"] += 1
                        record["status"] = "empty"
                        self._write_record(report, record)
                        continue
                    source_key = self._normalise_source_key(str(raw_name))
                    target_key = self._target_key(source_key, options["prefix"])
                    record.update({"source_key": source_key, "target_key": target_key})
                    try:
                        if dry_run:
                            record["status"] = "planned"
                        elif verify_only:
                            result = self._verify_target(destination, target_key)
                            record.update(result)
                            if result["status"] == "verified":
                                counters["verified"] += 1
                            else:
                                counters["errors"] += 1
                        else:
                            result = self._migrate_one(
                                session=session,
                                destination=destination,
                                source_base=source_base,
                                source_key=source_key,
                                target_key=target_key,
                                timeout=options["timeout"],
                                retries=options["retries"],
                                force=options["force"],
                            )
                            record.update(result)
                            if options["rewrite_db"] and result["status"] in ("copied", "skipped"):
                                verification = self._verify_target(destination, target_key)
                                if verification["status"] != "verified":
                                    raise RuntimeError(
                                        "refusing DB rewrite: target verification failed: "
                                        + verification.get("error", "unknown error")
                                    )
                                new_name = f"{db_prefix}/{source_key}"
                                updated = model.objects.filter(pk=object_id).update(
                                    **{field.name: new_name}
                                )
                                if updated != 1:
                                    raise RuntimeError("DB rewrite affected an unexpected number of rows")
                                record.update({"db_name": new_name, "db_updated": True})
                            counters[result["status"]] = counters.get(result["status"], 0) + 1
                    except Exception as exc:  # keep processing independent records
                        counters["errors"] += 1
                        record.update({"status": "error", "error": f"{type(exc).__name__}: {exc}"})
                    self._write_record(report, record)
                if options["limit"] is not None and counters["references"] >= options["limit"]:
                    break
        self.stdout.write(
            self.style.SUCCESS(
                "Processed {references} references: {copied} copied, {skipped} skipped, "
                "{verified} verified, {empty} empty, {errors} errors. Report: {report}".format(
                    report=report_path, **counters
                )
            )
        )
        if counters["errors"]:
            raise CommandError("Migration completed with errors; inspect the JSONL report")

    @staticmethod
    def _setting(cli_value, name, default):
        if cli_value is not None:
            return cli_value
        return os.getenv(name, getattr(settings, name, default))

    def _destination(self, options):
        endpoint = self._setting(options.get("endpoint"), "MINIO_ENDPOINT", "")
        bucket = self._setting(options.get("bucket"), "MINIO_BUCKET", "")
        access_key = self._setting(options.get("access_key"), "MINIO_ACCESS_KEY", "")
        secret_key = self._setting(options.get("secret_key"), "MINIO_SECRET_KEY", "")
        if not endpoint or not bucket or not access_key or not secret_key:
            raise CommandError(
                "MinIO endpoint, bucket, access key and secret key are required "
                "(MINIO_ENDPOINT, MINIO_BUCKET, MINIO_ACCESS_KEY, MINIO_SECRET_KEY)"
            )
        try:
            import boto3
            from botocore.config import Config
        except ImportError as exc:
            raise CommandError("boto3 is required; install django-storages[s3] and boto3") from exc
        return {
            "client": boto3.client(
                "s3",
                endpoint_url=endpoint.rstrip("/"),
                aws_access_key_id=access_key,
                aws_secret_access_key=secret_key,
                region_name=os.getenv("MINIO_REGION", getattr(settings, "MINIO_REGION", "us-east-1")),
                config=Config(signature_version="s3v4", s3={"addressing_style": "path"}),
            ),
            "bucket": bucket,
        }

    @staticmethod
    def _models(labels: Optional[Iterable[str]]):
        all_models = list(apps.get_models())
        if not labels:
            return all_models
        wanted = {label.lower() for label in labels}
        selected = [m for m in all_models if m._meta.label_lower in wanted]
        unknown = wanted - {m._meta.label_lower for m in selected}
        if unknown:
            raise CommandError("Unknown model label(s): " + ", ".join(sorted(unknown)))
        return selected

    @staticmethod
    def _file_fields(models):
        for model in models:
            for field in model._meta.concrete_fields:
                if isinstance(field, FileField):
                    yield model, field

    @staticmethod
    def _base_record(model, field, object_id, raw_name):
        return {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "model": model._meta.label,
            "pk": object_id,
            "field": field.name,
            "source_name": str(raw_name or ""),
        }

    @staticmethod
    def _normalise_source_key(name: str) -> str:
        """Convert DB values or old absolute URLs to a safe FastDFS path."""
        value = name.strip().replace("\\", "/")
        parsed = urlsplit(value)
        if parsed.scheme and parsed.netloc:
            value = unquote(parsed.path)
        else:
            value = unquote(value.split("?", 1)[0].split("#", 1)[0])
        # Reject traversal before normpath can collapse ``../`` into a safe-looking key.
        if any(part == ".." for part in value.split("/")):
            raise ValueError("invalid FastDFS key: path traversal")
        value = posixpath.normpath("/" + value).lstrip("/")
        if value in ("", ".") or value.startswith("../"):
            raise ValueError("invalid FastDFS key")
        return value

    @staticmethod
    def _target_key(source_key: str, prefix: str) -> str:
        clean_prefix = Command._clean_prefix(prefix)
        if not clean_prefix:
            raise ValueError("destination prefix cannot be empty")
        if clean_prefix.endswith("/legacy"):
            return f"{clean_prefix}/{source_key}"
        return f"{clean_prefix}/legacy/{source_key}"

    @staticmethod
    def _clean_prefix(prefix: str) -> str:
        return "/".join(part for part in str(prefix).replace("\\", "/").split("/") if part)

    @staticmethod
    def _report_path(value):
        if value:
            return Path(value)
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        # manage.py is normally invoked from the project root, alongside logs/.
        return Path.cwd() / "logs" / f"fastdfs-minio-{stamp}.jsonl"

    @staticmethod
    def _write_record(report, record):
        report.write(json.dumps(record, ensure_ascii=False, default=str) + "\n")
        report.flush()

    def _migrate_one(self, session, destination, source_base, source_key, target_key, timeout, retries, force):
        client, bucket = destination["client"], destination["bucket"]
        if not force:
            existing = self._head(client, bucket, target_key, retries)
            if existing is not None and existing.get("Metadata", {}).get("sha256"):
                return {"status": "skipped", "size": existing.get("ContentLength"), "sha256": existing["Metadata"]["sha256"]}
        source_url = urljoin(source_base, source_key)
        temp = tempfile.SpooledTemporaryFile(max_size=8 * 1024 * 1024, mode="w+b")
        source_hash = hashlib.sha256()
        size = 0
        content_type = mimetypes.guess_type(source_key)[0] or "application/octet-stream"
        try:
            last_error = None
            for attempt in range(retries):
                try:
                    with session.get(source_url, stream=True, timeout=(timeout, timeout)) as response:
                        response.raise_for_status()
                        content_type = response.headers.get("Content-Type", content_type).split(";", 1)[0]
                        for chunk in response.iter_content(chunk_size=1024 * 1024):
                            if chunk:
                                temp.write(chunk)
                                source_hash.update(chunk)
                                size += len(chunk)
                    break
                except Exception as exc:
                    last_error = exc
                    temp.seek(0)
                    temp.truncate(0)
                    source_hash = hashlib.sha256()
                    size = 0
                    if attempt + 1 < retries:
                        time.sleep(min(2 ** attempt, 8))
            else:
                raise RuntimeError(f"source download failed: {last_error}")
            digest = source_hash.hexdigest()
            temp.seek(0)
            client.upload_fileobj(
                temp,
                bucket,
                target_key,
                ExtraArgs={"ContentType": content_type, "Metadata": {"sha256": digest}},
            )
            verification = self._verify_target(
                {"client": client, "bucket": bucket},
                target_key,
                expected_sha256=digest,
                expected_size=size,
            )
            if verification["status"] != "verified":
                raise RuntimeError("target verification failed after upload")
            return {"status": "copied", "size": size, "sha256": digest, "content_type": content_type}
        finally:
            temp.close()

    @staticmethod
    def _head(client, bucket, key, retries):
        last_error = None
        for attempt in range(retries):
            try:
                return client.head_object(Bucket=bucket, Key=key)
            except client.exceptions.NoSuchKey:
                return None
            except Exception as exc:
                # MinIO/boto3 commonly reports a missing key as ClientError 404.
                if getattr(exc, "response", {}).get("ResponseMetadata", {}).get("HTTPStatusCode") == 404:
                    return None
                last_error = exc
                if attempt + 1 < retries:
                    time.sleep(min(2 ** attempt, 8))
        raise RuntimeError(f"target HEAD failed: {last_error}")

    def _verify_target(self, destination, key, expected_sha256=None, expected_size=None):
        try:
            head = self._head(destination["client"], destination["bucket"], key, retries=3)
            if head is None:
                return {"status": "error", "error": "target object missing"}
            metadata_digest = head.get("Metadata", {}).get("sha256")
            if not metadata_digest:
                return {"status": "error", "error": "target object has no sha256 metadata"}
            size = head.get("ContentLength")
            if expected_size is not None and size != expected_size:
                return {"status": "error", "error": f"size mismatch: expected {expected_size}, got {size}"}
            if expected_sha256 is not None and metadata_digest != expected_sha256:
                return {"status": "error", "error": "sha256 metadata mismatch"}

            # Hash the object body as well as its metadata. This catches a corrupt
            # or manually replaced object carrying stale metadata.
            body = destination["client"].get_object(Bucket=destination["bucket"], Key=key)["Body"]
            digest = hashlib.sha256()
            actual_size = 0
            try:
                for chunk in body.iter_chunks(chunk_size=1024 * 1024):
                    if chunk:
                        digest.update(chunk)
                        actual_size += len(chunk)
            finally:
                body.close()
            actual_digest = digest.hexdigest()
            if actual_size != size:
                return {"status": "error", "error": f"body size mismatch: expected {size}, got {actual_size}"}
            if actual_digest != metadata_digest:
                return {"status": "error", "error": "sha256 content mismatch"}
            return {"status": "verified", "size": actual_size, "sha256": actual_digest}
        except Exception as exc:
            return {"status": "error", "error": f"{type(exc).__name__}: {exc}"}
