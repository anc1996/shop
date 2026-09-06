"""Vendor-neutral storage helpers for admin upload endpoints."""

import logging
from django.core.files.storage import default_storage
from shop.utils.upload_utils import build_unique_filename


logger = logging.getLogger(__name__)


def save_upload(uploaded_file, prefix):
    """Save an uploaded file and return its storage-relative name."""
    original_name = getattr(uploaded_file, "name", "upload.jpg") or "upload.jpg"
    name = build_unique_filename(prefix, original_name)
    return default_storage.save(name, uploaded_file)


def delete_stored_file(name):
    """Best-effort deletion; a missing object is not an API failure."""
    if not name:
        return
    try:
        default_storage.delete(name)
    except Exception:
        logger.exception("Unable to delete stored file %s", name)
