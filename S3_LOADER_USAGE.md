# S3DataLoader Usage Guide

## Overview

The `S3DataLoader` is a drop-in replacement for the original `DataLoader` that reads data directly from S3 instead of querying AWS Athena. This migration eliminates the dependency on Athena tables and provides more direct access to the raw survey data.

## Quick Start

### Basic Usage

```python
from unified_trauma_analyzer.data.s3_loader import S3DataLoader

# Initialize the loader
loader = S3DataLoader(
    bucket='sandbox-sparvaresh',
    clinical_prefix='testing/clinical/qualtrics/flattened_data/',
    session_summary_path='testing/app_session_processed/session_summary.parquet',
    cache_dir='./cache'  # Optional: enable caching
)

# Load all data for specific cohorts
data = loader.load_all(cohort_filter=[11, 12])

# Access the data
raps_df = data['raps']
lec_df = data['lec']
ctq_df = data['ctq']
cohort_info_df = data['cohort_info']
```

### With Caching (Recommended for Production)

```python
loader = S3DataLoader(
    cache_dir='./s3_cache'  # Speeds up repeated loads
)

# First load will read from S3 and cache
data = loader.load_all(cohort_filter=[11])

# Subsequent loads will use cache
data = loader.load_all(cohort_filter=[11])

# Force reload from S3 (bypass cache)
data = loader.load_all(cohort_filter=[11], force_reload=True)
```

### Testing with Limited Files

For testing or development, you can limit the number of files loaded:

```python
loader = S3DataLoader(
    max_files=50,  # Only load first 50 survey files
    cache_dir=None  # Disable cache for testing
)

data = loader.load_all(cohort_filter=[11])
```

## Data Format

The S3DataLoader returns data in the same format as the original DataLoader:

### RAPS Data
- **Format**: Long format
- **Columns**: `recipient_id`, `raps_response`
- **Source**: `rap0` column from flattened_data
- One row per participant with trauma description

### LEC Data
- **Format**: Wide format
- **Columns**: `recipient_id`, `lec_worst_event`, `lec_when`, `lec_exposure_type`, ...
- **Source**: `le19`, `le20`, `le21_*` columns from flattened_data
- One row per participant

### CTQ Data
- **Format**: Long format (for compatibility with analyzers)
- **Columns**: `recipient_id`, `variable_name`, `user_response`
- **Source**: `ctq1_1` through `ctq28_1` columns from flattened_data
- 28 rows per participant (one per CTQ item)

### Cohort Info
- **Format**: Wide format
- **Columns**: `recipient_id`, `cohort`, `session_id`, `session_configuration_uuid`
- **Source**: `session_summary.parquet`
- One row per participant

## Key Differences from Original DataLoader

| Feature | Original (Athena) | New (S3) |
|---------|------------------|----------|
| Data Source | AWS Athena tables | S3 parquet files |
| Join Key | Direct recipient_id | `iid` → `recipient_id` |
| Cohort Source | `master_query_session_completion_check` | `session_summary.parquet` |
| RAPS Source | `mp_raps_surveys` | `rap0` column |
| LEC Source | `qualtrics_surveys_mp` | `le19`, `le20`, `le21_*` columns |
| CTQ Source | `qualtrics_surveys_mp` | `ctq1_1` through `ctq28_1` columns |
| Data Format | Long format | Wide format (converted to long) |
| Cohort Filter | "Messy Prototyping" location | Cohort numbers 5-12 |

## Migration Guide

### Step 1: Update Imports

```python
# Old
from unified_trauma_analyzer.data.loader import DataLoader

# New
from unified_trauma_analyzer.data.s3_loader import S3DataLoader
```

### Step 2: Update Initialization

```python
# Old
loader = DataLoader(
    database='data_quality',
    cache_dir='./cache'
)

# New
loader = S3DataLoader(
    bucket='sandbox-sparvaresh',
    cache_dir='./cache'
)
```

### Step 3: Update Cohort Filters

The old loader used cohorts 2, 3, 4 from "Messy Prototyping". The new loader uses cohorts 5-12 from the current study:

```python
# Old cohorts
cohort_filter = [2, 3, 4]

# New cohorts (choose based on your needs)
cohort_filter = [11, 12]  # Or [5, 6, 7, 8, 9, 10, 11, 12]
```

### Step 4: No Changes to Analysis Code

The rest of your analysis code should work without changes! The data format is identical.

## Column Mappings

### S3 → Output Format

| S3 Column | Output Column | Data Type |
|-----------|---------------|-----------|
| `iid` | `recipient_id` | string |
| `rap0` | `raps_response` | string |
| `le19` | `lec_worst_event` | string |
| `le20` | `lec_when` | string |
| `le21_1` | `lec_exposure_type` | string |
| `ctq1_1` | `ctq1` (variable_name) | numeric |
| ... | ... | ... |
| `ctq28_1` | `ctq28` (variable_name) | numeric |

### Join Strategy

```
flattened_data (iid) → session_summary (recipient_id) → cohort
```

1. Load all parquet files from `flattened_data/`
2. Join with `session_summary` using `iid` = `recipient_id`
3. Filter by cohort if specified
4. Extract relevant columns (rap0, le*, ctq*)
5. Transform to expected format

## Performance Considerations

### Loading Time
- **First load** (no cache): ~2-3 minutes for all files
- **Cached load**: ~1 second
- **Limited files** (max_files=50): ~5-10 seconds

### Memory Usage
- Full dataset: ~500MB-1GB in memory
- Recommended: Use caching to avoid repeated S3 reads

### Best Practices
1. **Always use caching in production** (`cache_dir='./cache'`)
2. **Use `force_reload=False`** for repeated analyses
3. **Use `max_files` for testing** to speed up development
4. **Filter by cohort** to reduce memory usage if analyzing specific cohorts

## Troubleshooting

### No RAPS data loaded
- Check that `rap0` column exists in flattened_data
- Verify participants have filled in trauma descriptions
- Try loading more files (increase `max_files` or remove limit)

### Low match rate on joins
- Verify `iid` column exists in flattened_data
- Check that `recipient_id` exists in session_summary
- Ensure cohort filter matches available cohorts

### Slow loading
- Enable caching: `cache_dir='./cache'`
- Limit files for testing: `max_files=50`
- Filter by specific cohorts: `cohort_filter=[11]`

## Example: Complete Analysis Pipeline

```python
from unified_trauma_analyzer.data.s3_loader import S3DataLoader
from unified_trauma_analyzer.analysis.trauma_analyzer import TraumaAnalyzer
from unified_trauma_analyzer.analysis.ctq_analyzer import CTQAnalyzer
from unified_trauma_analyzer.analysis.temporal_analyzer import TemporalAnalyzer

# 1. Load data from S3
loader = S3DataLoader(cache_dir='./s3_cache')
data = loader.load_all(cohort_filter=[11, 12])

# 2. Analyze trauma categories
trauma_analyzer = TraumaAnalyzer()
trauma_results = trauma_analyzer.analyze(data['raps'])

# 3. Analyze CTQ
ctq_analyzer = CTQAnalyzer()
ctq_results = ctq_analyzer.analyze(data['ctq'])

# 4. Analyze temporal patterns
temporal_analyzer = TemporalAnalyzer()
temporal_results = temporal_analyzer.analyze(
    data['raps'],
    data['lec']
)

# 5. Combine results
combined = trauma_results.merge(ctq_results, on='recipient_id')
combined = combined.merge(temporal_results, on='recipient_id')

print(f"Analysis complete for {len(combined)} participants")
```

## Testing

Run the test suite to verify the S3 loader:

```bash
python test_s3_loader.py
```

This will:
1. Load a sample of data (50 files)
2. Verify all columns are present
3. Check data format compatibility
4. Confirm the loader is ready for production use

---

**Status**: ✓ Ready for production use
**Last Updated**: 2025-11-04
**Maintained By**: Unified Trauma Analyzer Team
