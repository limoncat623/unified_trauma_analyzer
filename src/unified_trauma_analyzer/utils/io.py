"""I/O Utilities - Helper functions for saving and loading data."""
import pandas as pd
import json
from pathlib import Path
from typing import Any, Dict

def save_dataframe(df: pd.DataFrame, filepath: str, format: str = 'both') -> None:
    filepath = Path(filepath)
    if format in ['csv', 'both']:
        df.to_csv(filepath.with_suffix('.csv'), index=False)
    if format in ['parquet', 'both']:
        df.to_parquet(filepath.with_suffix('.parquet'), index=False)

def save_json(data: Dict[str, Any], filepath: str) -> None:
    filepath = Path(filepath)
    filepath.parent.mkdir(exist_ok=True, parents=True)
    with open(filepath, 'w') as f:
        json.dump(data, f, indent=2, default=str)

def load_json(filepath: str) -> Dict[str, Any]:
    with open(filepath, 'r') as f:
        return json.load(f)
