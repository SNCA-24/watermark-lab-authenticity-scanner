"""Data models for watermarking operations."""

from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Optional, Tuple
import numpy as np
import logging

logger = logging.getLogger(__name__)


@dataclass
class ImageData:
    """Represents an image with metadata."""
    
    data: np.ndarray  # float32, [0,1]
    format: str  # 'PNG', 'JPEG', etc.
    dimensions: Tuple[int, int]  # (height, width)
    colorspace: str  # 'grayscale', 'RGB'
    sha256: str  # File hash
    path: Optional[Path] = None
    
    def to_uint8(self) -> np.ndarray:
        """Convert to uint8 [0,255]."""
        return np.clip(self.data * 255, 0, 255).astype(np.uint8)
    
    def validate(self) -> bool:
        """Validate data integrity."""
        is_valid = (
            self.data.dtype == np.float32 and
            self.data.min() >= 0 and
            self.data.max() <= 1 and
            self.dimensions == self.data.shape[:2]
        )
        
        if not is_valid:
            logger.warning(f"ImageData validation failed: dtype={self.data.dtype}, range=[{self.data.min()}, {self.data.max()}], shape={self.data.shape}")
        
        return is_valid


@dataclass
class EmbedResult:
    """Result of watermark embedding."""
    
    watermarked_image: ImageData
    metrics: dict  # {'psnr': float, 'ssim': float}
    parameters: dict  # {'alpha': float, 'wavelet': str, ...}
    timestamp: datetime
    sidecar_path: Optional[Path] = None
    
    def to_sidecar_json(self) -> dict:
        """Generate sidecar JSON metadata."""
        sidecar = {
            'alpha': self.parameters['alpha'],
            'wavelet': self.parameters['wavelet'],
            'levels': self.parameters['levels'],
            'bands': self.parameters['bands'],
            'wm_shape': self.parameters['wm_shape'],
            'wm_binarize_threshold': self.parameters.get('binarize_threshold', 0.5),
            'cover_sha256': self.parameters['cover_sha256'],
            'wm_sha256': self.parameters['wm_sha256'],
            'rand_seed': self.parameters.get('seed', 1337),
            'created_at': self.timestamp.strftime('%Y-%m-%dT%H:%M:%SZ')
        }
        
        logger.debug(f"Generated sidecar JSON: alpha={sidecar['alpha']}, wavelet={sidecar['wavelet']}")
        
        return sidecar


@dataclass
class ExtractResult:
    """Result of watermark extraction."""
    
    extracted_watermark: ImageData
    correlation: float  # 0-1
    ber: Optional[float] = None  # If ground truth available
    parameters: Optional[dict] = None
    
    def is_valid(self, threshold: float = 0.9) -> bool:
        """Check if extraction is valid based on correlation threshold."""
        is_valid = self.correlation >= threshold
        
        if not is_valid:
            logger.warning(f"Extraction validation failed: correlation={self.correlation:.3f} < threshold={threshold}")
        
        return is_valid


@dataclass
class AttackResult:
    """Result of applying an attack."""
    
    attacked_image: ImageData
    attack_type: str  # 'jpeg', 'noise', 'rotation', 'scale', 'combo'
    attack_params: dict  # {'quality': 80} or {'sigma': 5}, etc.
    metrics: dict  # {'psnr': float, 'ssim': float, 'ber': float}
    runtime: float  # seconds
    seed: int


@dataclass
class BatchRunMetadata:
    """Metadata for a batch run."""
    
    run_id: str  # timestamp-based
    dataset: str  # 'UCID', 'BOSS', etc.
    dataset_hashes: list
    profile: dict  # Attack profile JSON
    git_commit: str
    python_version: str
    platform: str  # 'darwin', 'linux', etc.
    start_time: datetime
    end_time: Optional[datetime] = None
    total_images: int = 0
    successful: int = 0
    failed: int = 0
    
    def to_manifest(self) -> dict:
        """Generate run manifest."""
        manifest = {
            'run_id': self.run_id,
            'dataset': self.dataset,
            'dataset_hashes': self.dataset_hashes,
            'profile': self.profile,
            'git_commit': self.git_commit,
            'python_version': self.python_version,
            'platform': self.platform,
            'start_time': self.start_time.isoformat(),
            'end_time': self.end_time.isoformat() if self.end_time else None,
            'statistics': {
                'total': self.total_images,
                'successful': self.successful,
                'failed': self.failed
            }
        }
        
        logger.info(f"Generated run manifest: run_id={self.run_id}, total={self.total_images}, successful={self.successful}")
        
        return manifest


@dataclass
class AuthenticityCard:
    """Multi-signal authenticity assessment."""
    
    image_id: str
    provenance: dict  # C2PA results
    known_watermarks: dict  # Stability, etc.
    forensics: dict  # ELA, double-JPEG
    risk_level: str  # 'low', 'medium', 'high'
    top_reasons: list  # Top 3 reasons
    caveats: list  # Mandatory caveats
    timestamp: datetime
    
    def to_json(self) -> dict:
        """Export as JSON."""
        return {
            'image_id': self.image_id,
            'provenance': self.provenance,
            'known_watermarks': self.known_watermarks,
            'forensics': {
                **self.forensics,
                'risk': self.risk_level,
                'reasons': self.top_reasons
            },
            'caveats': self.caveats,
            'timestamp': self.timestamp.isoformat()
        }
