"""Custom exceptions for watermark lab."""


class WatermarkLabError(Exception):
    """Base exception for watermark lab."""
    
    code: str = "E_UNKNOWN"
    
    def __init__(self, message: str, details: dict = None):
        self.message = message
        self.details = details or {}
        super().__init__(self.message)


class ImageFormatError(WatermarkLabError):
    """E_BAD_IMAGE_FORMAT - Invalid or unsupported image format."""
    
    code = "E_BAD_IMAGE_FORMAT"
    
    def __init__(self, message: str = "Invalid or unsupported image format", details: dict = None):
        super().__init__(message, details)


class SizeMismatchError(WatermarkLabError):
    """E_SIZE_MISMATCH - Image dimensions incompatible."""
    
    code = "E_SIZE_MISMATCH"
    
    def __init__(self, message: str = "Image dimensions are incompatible", details: dict = None):
        super().__init__(message, details)


class AlphaRangeError(WatermarkLabError):
    """E_ALPHA_RANGE - Alpha value out of valid range."""
    
    code = "E_ALPHA_RANGE"
    
    def __init__(self, message: str = "Alpha value out of valid range [0, 0.05]", details: dict = None):
        super().__init__(message, details)


class C2PAToolMissingError(WatermarkLabError):
    """E_C2PA_TOOL_MISSING - c2patool not found."""
    
    code = "E_C2PA_TOOL_MISSING"
    
    def __init__(self, message: str = "c2patool not found", details: dict = None):
        if details is None:
            details = {
                'installation': 'Install c2patool: brew install c2patool (macOS) or visit https://github.com/contentauth/c2patool'
            }
        super().__init__(message, details)


class ScanTimeoutError(WatermarkLabError):
    """E_SCAN_TIMEOUT - Scanner exceeded latency budget."""
    
    code = "E_SCAN_TIMEOUT"
    
    def __init__(self, message: str = "Scanner exceeded timeout", details: dict = None):
        super().__init__(message, details)
