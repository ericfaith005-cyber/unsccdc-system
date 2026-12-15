import mimetypes

from cloudinary_storage.storage import MediaCloudinaryStorage


class ExploreMediaCloudinaryStorage(MediaCloudinaryStorage):
    """Store Explore images and videos using the correct Cloudinary resource type."""

    def _get_resource_type(self, name):
        content_type, _ = mimetypes.guess_type(name)

        if content_type and content_type.startswith("video/"):
            return "video"

        return "image"