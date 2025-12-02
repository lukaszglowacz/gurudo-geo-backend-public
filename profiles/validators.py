from django.core.exceptions import ValidationError
from django.core.files.images import get_image_dimensions


def validate_image_file_size(value):
    """
    Validate that the uploaded image file does not exceed the allowed size limit.

    Args:
        value (UploadedFile): The uploaded image file.

    Raises:
        ValidationError: If the file exceeds 2MB.
    """
    max_size = 2 * 1024 * 1024  # 2MB

    if value.size > max_size:
        raise ValidationError(
            f"Image file is too large. Maximum allowed size is {max_size / (1024 * 1024):.0f}MB."
        )


def validate_image_dimensions(image):
    """
    Validate that the uploaded image does not exceed the maximum allowed dimensions.

    Args:
        image (ImageFile): The uploaded image file.

    Raises:
        ValidationError: If the image width or height exceeds 4096px.
    """
    max_width = 4096
    max_height = 4096

    width, height = get_image_dimensions(image)

    if width > max_width or height > max_height:
        raise ValidationError(
            f"Image dimensions are too large. Maximum allowed size is {max_width}x{max_height}px."
        )
