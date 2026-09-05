"""Vendor-neutral storage helpers for admin upload endpoints."""

import logging
from pathlib import PurePosixPath
from uuid import uuid4

from django.core.files.storage import default_storage


logger = logging.getLogger(__name__)


def save_upload(uploaded_file, prefix):
    """Save an uploaded file and return its storage-relative name."""
    original_name = getattr(uploaded_file, "name", "upload.bin") or "upload.bin"
    suffix = PurePosixPath(str(original_name).replace("\\", "/")).suffix
    name = "%s/%s%s" % (prefix.strip("/"), uuid4().hex, suffix)
    return default_storage.save(name, uploaded_file)


def delete_stored_file(name):
    """Best-effort deletion; a missing object is not an API failure."""
    if not name:
        return
    try:
        default_storage.delete(name)
    except Exception:
        logger.exception("Unable to delete stored file %s", name)

