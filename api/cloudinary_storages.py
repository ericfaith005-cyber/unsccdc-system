import mimetypes
import os

import cloudinary
from cloudinary_storage.storage import MediaCloudinaryStorage


class ExploreMediaCloudinaryStorage(MediaCloudinaryStorage):
    """Store Explore images and videos using the correct resource type."""

    def _get_resource_type(self, name):
        content_type, _ = mimetypes.guess_type(name)

        if content_type and content_type.startswith("video/"):
            return "video"

        return "image"


class PrivateMediaCloudinaryStorage(MediaCloudinaryStorage):
    """Upload confidential files as authenticated Cloudinary assets."""

    def _get_resource_type(self, name):
        content_type, _ = mimetypes.guess_type(name)

        if content_type:
            if content_type.startswith("image/"):
                return "image"
            if content_type.startswith("video/"):
                return "video"

        return "raw"

    def _upload(self, name, content):
        options = {
            "use_filename": True,
            "resource_type": self._get_resource_type(name),
            "tags": self.TAG,
            "type": "authenticated",
        }

        folder = os.path.dirname(name)
        if folder:
            options["folder"] = folder

        return cloudinary.uploader.upload(content, **options)

    def url(self, name):
        raise ValueError(
            "Private files cannot use public storage URLs. "
            "Use the authorized private-media delivery endpoint."
        )