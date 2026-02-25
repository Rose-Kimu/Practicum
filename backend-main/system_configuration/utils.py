
import os
import secrets
import string
from uuid import uuid4
from django.utils.timezone import now
from rest_framework.pagination import PageNumberPagination


class StandardResultsSetPagination(PageNumberPagination):
    page_size = 25
    page_size_query_param = "page_size"
    max_page_size = 1000


def get_random_code(length=12):
    alphabet = string.ascii_letters + string.digits
    coupon = "".join(secrets.SystemRandom().choice(alphabet)
                     for n in range(length))
    return coupon


def get_root_path(last_path):

    _now = now()
    return f"{last_path}/{_now.strftime('%Y/%m/%d/')}"


def image_upload_path(instance, filename, field_name=""):
    """
    Generates a path like: development/<app>/<model>/<field>/<name-random.ext>
    """
    app_label = instance._meta.app_label
    model_name = instance._meta.model_name

    ext = filename.split('.')[-1]
    base_name = os.path.splitext(filename)[0] or uuid4().hex

    unique_name = f"{base_name}-{get_random_code(length=5)}.{ext}"
    upload_to = get_root_path(f"{app_label}/{model_name}/{field_name}/")

    return os.path.join(upload_to, unique_name)


def photo_upload_path(instance, filename):
    return image_upload_path(instance, filename, "photo_url")


def logo_upload_path(instance, filename):
    return image_upload_path(instance, filename, "logo")


def validate_file(value):
    import os
    from django.core.exceptions import ValidationError

    ext = os.path.splitext(value.name)[1]  # [0] returns path+filename
    valid_extensions = [
        ".pdf",
    ]
    filesize = value.size
    if not ext.lower() in valid_extensions:
        raise ValidationError("Unsupported file extension.")
    if filesize > 9097152:
        raise ValidationError(
            "The maximum file size that can be uploaded is 9MB")


def validate_image(value):
    import os
    from django.core.exceptions import ValidationError

    ext = os.path.splitext(value.name)[1]  # [0] returns path+filename
    valid_extensions = [".jpg", ".png", ".jpeg", ".webp"]
    filesize = value.size
    if not ext.lower() in valid_extensions:
        raise ValidationError("Unsupported file extension.")
    if filesize > 10000000:
        raise ValidationError(
            "The maximum file size that can be uploaded is 10MB")


def validate_pdf(value):
    import os
    from django.core.exceptions import ValidationError

    ext = os.path.splitext(value.name)[1]  # [0] returns path+filename
    valid_extensions = [".pdf"]
    filesize = value.size
    if not ext.lower() in valid_extensions:
        raise ValidationError("Unsupported file extension.")
    if filesize > 10000000:
        raise ValidationError(
            "The maximum file size that can be uploaded is 10MB")
