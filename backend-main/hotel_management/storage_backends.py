# hotel_management/storage_backends.py

import os
from django.conf import settings
from storages.backends.s3boto3 import S3Boto3Storage


class MediaStorage(S3Boto3Storage):
    def __init__(self, *args, **kwargs):
        # Explicitly use the DEVELOPMENT_MODE setting to choose correct folder
        if getattr(settings, 'DEVELOPMENT_MODE', False):
            kwargs['location'] = 'media/development'
        else:
            kwargs['location'] = 'media/production'
        super().__init__(*args, **kwargs)

    file_overwrite = False
