"""
Cache Manager Module

Handles caching of data to speed up repeated analyses.
"""

from typing import Optional
import pandas as pd
from pathlib import Path
import warnings


class CacheManager:
    """
    Manage cached data files.

    Supports Parquet format for efficient storage and loading.
    """

    def __init__(self, cache_dir: Optional[str] = None):
        """
        Initialize cache manager.

        Args:
            cache_dir: Directory for cache files (None = disable caching)
        """
        self.cache_dir = Path(cache_dir) if cache_dir else None

        if self.cache_dir:
            self.cache_dir.mkdir(exist_ok=True, parents=True)

    def save(self, key: str, data: pd.DataFrame) -> None:
        """
        Save DataFrame to cache.

        Args:
            key: Cache key (will be used as filename)
            data: DataFrame to cache
        """
        if not self.cache_dir:
            return

        try:
            cache_file = self.cache_dir / f"{key}.parquet"
            data.to_parquet(cache_file, index=False)
        except Exception as e:
            warnings.warn(f"Failed to save cache for {key}: {str(e)}")

    def load(self, key: str) -> Optional[pd.DataFrame]:
        """
        Load DataFrame from cache.

        Args:
            key: Cache key

        Returns:
            Cached DataFrame or None if not found
        """
        if not self.cache_dir:
            return None

        try:
            cache_file = self.cache_dir / f"{key}.parquet"
            if cache_file.exists():
                print(f"    Loading from cache: {key}")
                return pd.read_parquet(cache_file)
        except Exception as e:
            warnings.warn(f"Failed to load cache for {key}: {str(e)}")

        return None

    def clear(self, key: Optional[str] = None) -> None:
        """
        Clear cache files.

        Args:
            key: Specific key to clear (None = clear all)
        """
        if not self.cache_dir:
            return

        if key:
            cache_file = self.cache_dir / f"{key}.parquet"
            if cache_file.exists():
                cache_file.unlink()
        else:
            # Clear all cache files
            for cache_file in self.cache_dir.glob("*.parquet"):
                cache_file.unlink()

    def get_cache_info(self) -> dict:
        """Get information about cached files."""
        if not self.cache_dir or not self.cache_dir.exists():
            return {'cache_enabled': False}

        cache_files = list(self.cache_dir.glob("*.parquet"))

        return {
            'cache_enabled': True,
            'cache_dir': str(self.cache_dir),
            'n_files': len(cache_files),
            'files': [f.stem for f in cache_files]
        }
