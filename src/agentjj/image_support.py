"""Image support for Gemini integration."""

import base64
import mimetypes
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional, Tuple, Union
import io


# Supported image formats
SUPPORTED_FORMATS = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".gif": "image/gif",
    ".webp": "image/webp",
    ".bmp": "image/bmp",
}

# Maximum image size (10MB)
MAX_IMAGE_SIZE = 10 * 1024 * 1024


@dataclass
class ImageData:
    """Processed image data for API usage."""
    mime_type: str
    data: bytes
    base64_data: str
    width: Optional[int] = None
    height: Optional[int] = None
    file_path: Optional[str] = None
    size_bytes: int = 0

    def to_gemini_part(self) -> dict:
        """Convert to Gemini API part format."""
        return {
            "inline_data": {
                "mime_type": self.mime_type,
                "data": self.base64_data,
            }
        }


class ImageProcessor:
    """Processor for handling images."""

    def __init__(self, max_size: int = MAX_IMAGE_SIZE):
        """Initialize the processor."""
        self.max_size = max_size

    def is_supported(self, file_path: str) -> bool:
        """Check if image format is supported."""
        ext = Path(file_path).suffix.lower()
        return ext in SUPPORTED_FORMATS

    def load_image(self, file_path: str) -> Optional[ImageData]:
        """Load an image from file.

        Args:
            file_path: Path to the image file

        Returns:
            ImageData if successful, None if failed
        """
        path = Path(file_path)

        if not path.exists():
            return None

        ext = path.suffix.lower()
        if ext not in SUPPORTED_FORMATS:
            return None

        # Check file size
        size = path.stat().st_size
        if size > self.max_size:
            return None

        # Read image data
        with open(path, "rb") as f:
            data = f.read()

        # Encode to base64
        base64_data = base64.b64encode(data).decode("utf-8")

        # Get dimensions if PIL is available
        width, height = self._get_dimensions(data)

        return ImageData(
            mime_type=SUPPORTED_FORMATS[ext],
            data=data,
            base64_data=base64_data,
            width=width,
            height=height,
            file_path=str(path),
            size_bytes=size,
        )

    def load_from_bytes(
        self,
        data: bytes,
        mime_type: str = "image/png"
    ) -> Optional[ImageData]:
        """Load image from bytes.

        Args:
            data: Raw image bytes
            mime_type: MIME type of the image

        Returns:
            ImageData if successful, None if failed
        """
        if len(data) > self.max_size:
            return None

        base64_data = base64.b64encode(data).decode("utf-8")
        width, height = self._get_dimensions(data)

        return ImageData(
            mime_type=mime_type,
            data=data,
            base64_data=base64_data,
            width=width,
            height=height,
            size_bytes=len(data),
        )

    def _get_dimensions(self, data: bytes) -> Tuple[Optional[int], Optional[int]]:
        """Get image dimensions."""
        try:
            from PIL import Image
            img = Image.open(io.BytesIO(data))
            return img.size
        except ImportError:
            # PIL not available, try basic header parsing
            return self._parse_dimensions(data)
        except Exception:
            return None, None

    def _parse_dimensions(self, data: bytes) -> Tuple[Optional[int], Optional[int]]:
        """Parse dimensions from image header without PIL."""
        # PNG
        if data[:8] == b'\x89PNG\r\n\x1a\n':
            if len(data) >= 24:
                width = int.from_bytes(data[16:20], 'big')
                height = int.from_bytes(data[20:24], 'big')
                return width, height

        # JPEG
        if data[:2] == b'\xff\xd8':
            # Simple JPEG parsing
            i = 2
            while i < len(data) - 8:
                if data[i] != 0xff:
                    break
                marker = data[i + 1]
                if marker in (0xc0, 0xc1, 0xc2):  # SOF markers
                    height = int.from_bytes(data[i + 5:i + 7], 'big')
                    width = int.from_bytes(data[i + 7:i + 9], 'big')
                    return width, height
                length = int.from_bytes(data[i + 2:i + 4], 'big')
                i += 2 + length

        return None, None

    def resize_if_needed(
        self,
        image_data: ImageData,
        max_dimension: int = 4096
    ) -> ImageData:
        """Resize image if it exceeds max dimension.

        Args:
            image_data: Original image data
            max_dimension: Maximum width or height

        Returns:
            Resized ImageData or original if no resize needed
        """
        try:
            from PIL import Image

            if image_data.width and image_data.height:
                if max(image_data.width, image_data.height) <= max_dimension:
                    return image_data

            img = Image.open(io.BytesIO(image_data.data))
            img.thumbnail((max_dimension, max_dimension), Image.Resampling.LANCZOS)

            output = io.BytesIO()
            format_map = {
                "image/png": "PNG",
                "image/jpeg": "JPEG",
                "image/gif": "GIF",
                "image/webp": "WEBP",
                "image/bmp": "BMP",
            }
            fmt = format_map.get(image_data.mime_type, "PNG")
            img.save(output, format=fmt)
            data = output.getvalue()

            return self.load_from_bytes(data, image_data.mime_type)

        except ImportError:
            return image_data
        except Exception:
            return image_data


class ImageManager:
    """Manager for handling multiple images in a session."""

    def __init__(self):
        """Initialize the manager."""
        self.processor = ImageProcessor()
        self.images: List[ImageData] = []
        self.max_images = 10  # Maximum images per request

    def add_image(self, file_path: str) -> Optional[ImageData]:
        """Add an image from file path."""
        if len(self.images) >= self.max_images:
            return None

        image = self.processor.load_image(file_path)
        if image:
            self.images.append(image)
        return image

    def add_image_data(self, data: bytes, mime_type: str = "image/png") -> Optional[ImageData]:
        """Add an image from bytes."""
        if len(self.images) >= self.max_images:
            return None

        image = self.processor.load_from_bytes(data, mime_type)
        if image:
            self.images.append(image)
        return image

    def remove_image(self, index: int) -> bool:
        """Remove an image by index."""
        if 0 <= index < len(self.images):
            self.images.pop(index)
            return True
        return False

    def clear(self) -> None:
        """Clear all images."""
        self.images.clear()

    def get_gemini_parts(self) -> List[dict]:
        """Get all images as Gemini API parts."""
        return [img.to_gemini_part() for img in self.images]

    def get_total_size(self) -> int:
        """Get total size of all images in bytes."""
        return sum(img.size_bytes for img in self.images)

    def get_summary(self) -> str:
        """Get summary of loaded images."""
        if not self.images:
            return "No images loaded"

        lines = [f"📷 {len(self.images)} image(s) loaded:"]
        for i, img in enumerate(self.images):
            size_kb = img.size_bytes / 1024
            dim = f"{img.width}x{img.height}" if img.width and img.height else "unknown"
            name = Path(img.file_path).name if img.file_path else f"Image {i+1}"
            lines.append(f"  {i+1}. {name} ({dim}, {size_kb:.1f}KB)")

        return "\n".join(lines)


# Global instance
_image_processor: Optional[ImageProcessor] = None


def get_image_processor() -> ImageProcessor:
    """Get the global image processor instance."""
    global _image_processor
    if _image_processor is None:
        _image_processor = ImageProcessor()
    return _image_processor
