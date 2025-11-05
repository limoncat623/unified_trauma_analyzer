# How to Run the Complete Trauma Analysis

This guide shows you how to run the complete trauma analysis pipeline using the new S3 data loader.

## Quick Start (Recommended)

Run the analysis with default settings (cohorts 11-12, with caching):

```bash
cd /home/jovyan/workspace/unified_trauma_analyzer
python examples/run_analysis_s3.py
```

This will:
1. Load data from S3 for cohorts 11 and 12
2. Categorize trauma descriptions
3. Analyze CTQ (childhood trauma) data
4. Extract temporal information (time since trauma)
5. Combine everything into a single dataset
6. Export results as CSV and Parquet files

**Output location:** `./s3_analysis_output/`

## Usage Options

### Analyze Specific Cohorts

```bash
# Analyze just cohort 11
python examples/run_analysis_s3.py --cohorts 11

# Analyze multiple specific cohorts
python examples/run_analysis_s3.py --cohorts 8 9 10 11
```

### Analyze All Available Cohorts

```bash
# Analyze all cohorts (5-12)
python examples/run_analysis_s3.py --all-cohorts
```

### Change Output Directory

```bash
python examples/run_analysis_s3.py --output ./my_analysis_results/
```

### Disable Caching (Always Load Fresh Data)

```bash
# Slower, but ensures you get the latest data
python examples/run_analysis_s3.py --no-cache
```

### Test Mode (Quick Testing)

```bash
# Only loads 50 files for fast testing
python examples/run_analysis_s3.py --test-mode
```

### Combine Options

```bash
# All cohorts, specific output directory, no cache
python examples/run_analysis_s3.py --all-cohorts --output ./full_analysis/ --no-cache

# Specific cohorts in test mode
python examples/run_analysis_s3.py --cohorts 11 12 --test-mode
```

## Output Files

The analysis creates 3 files in the output directory:

1. **`analysis_cohorts_X_Y.csv`** - Full dataset in CSV format
   - One row per participant
   - All analysis results combined

2. **`analysis_cohorts_X_Y.parquet`** - Same data in Parquet format
   - More efficient for large datasets
   - Faster to load in Python/pandas

3. **`summary_cohorts_X_Y.json`** - Summary statistics
   - Participant counts
   - Top trauma categories
   - CTQ prevalence statistics

## Dataset Columns

The output dataset includes:

### Identifiers
- `recipient_id` - Unique participant identifier
- `cohort` - Study cohort number
- `session_id` - Session identifier

### Trauma Data (RAPS)
- `raps_response` - Full trauma description text
- `trauma_category` - Detailed trauma type (19 categories)
- `trauma_broad_category` - Broad category (e.g., "Violence", "Accident")
- `category_confidence` - Confidence score for categorization

### Childhood Trauma (CTQ)
- `ctq_total_score` - Total CTQ score (sum of all subscales)
- `ctq_emotional_abuse_score` - Emotional abuse subscale
- `ctq_physical_abuse_score` - Physical abuse subscale
- `ctq_sexual_abuse_score` - Sexual abuse subscale
- `ctq_emotional_neglect_score` - Emotional neglect subscale
- `ctq_physical_neglect_score` - Physical neglect subscale
- `ctq_any_significant` - Whether any subscale ≥ 13 (clinical cutoff)
- `ctq_n_significant_subscales` - Number of subscales ≥ 13

### Temporal Information
- `time_since_trauma_years` - Estimated years since trauma occurred
- `age_at_trauma` - Estimated age when trauma occurred
- `temporal_method` - Method used for extraction (e.g., "explicit_year", "relative_time")
- `temporal_confidence` - Confidence in temporal extraction (0.0-1.0)

## What Each Step Does

### Step 1: Load Data from S3
- Reads all survey responses from S3
- Joins with session_summary to get cohort info
- Filters by specified cohorts
- Extracts RAPS, LEC, and CTQ data

### Step 2: Categorize Trauma
- Analyzes trauma descriptions using keyword matching
- Assigns detailed category (19 types)
- Assigns broad category (6 types)
- Provides confidence scores

### Step 3: Analyze CTQ
- Calculates subscale scores (5 subscales)
- Calculates total score
- Identifies significant trauma (≥13 threshold)
- Computes prevalence statistics

### Step 4: Extract Temporal Information
- Searches for time expressions in trauma text
- Extracts years since trauma
- Calculates age at trauma (if possible)
- Provides extraction confidence

### Step 5: Combine and Export
- Merges all analyses into single dataset
- Exports to CSV and Parquet formats
- Creates summary statistics JSON

## Performance

### With Cache Enabled (Default)
- **First run:** 2-3 minutes (loads all data from S3)
- **Subsequent runs:** ~30 seconds (uses cached data)

### With Cache Disabled (--no-cache)
- **Every run:** 2-3 minutes (always loads from S3)

### Test Mode (--test-mode)
- **Every run:** ~10-20 seconds (only 50 files)
- Good for testing, but incomplete data

## Troubleshooting

### "No RAPS data available"
- The sample of files loaded doesn't include participants with trauma descriptions
- Try running without `--test-mode` to load all files
- Or try different cohorts

### "ModuleNotFoundError"
- Make sure you're in the correct directory: `/home/jovyan/workspace`
- The script automatically adds the src directory to the path

### Slow performance
- Enable caching (remove `--no-cache` flag)
- Cache is stored in `./s3_cache/` directory
- First run is always slower as it builds the cache

### Want to see more details?
- The script prints progress for each step
- Check the output directory for the JSON summary file
- Open the CSV file in a spreadsheet or pandas

## Advanced: Using in Your Own Scripts

You can also use the S3DataLoader directly in your own Python scripts:

```python
from unified_trauma_analyzer.data.s3_loader import S3DataLoader

# Load data
loader = S3DataLoader(cache_dir='./cache')
data = loader.load_all(cohort_filter=[11, 12])

# Access the data
raps_df = data['raps']  # Trauma descriptions
lec_df = data['lec']    # Life Events Checklist
ctq_df = data['ctq']    # Childhood Trauma Questionnaire
cohort_info = data['cohort_info']  # Cohort and session info

# Now run your own analysis...
```

See `S3_LOADER_USAGE.md` for more details.

---

**Questions?** Check the documentation:
- `S3_LOADER_USAGE.md` - Complete S3 loader documentation
- `S3_MIGRATION_PROGRESS.md` - Migration details and technical info
