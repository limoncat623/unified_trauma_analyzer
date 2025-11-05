# Unified Trauma Analyzer

A comprehensive Python package for analyzing trauma assessment data from research studies, combining RAPS (trauma narratives), LEC (life events), and CTQ (childhood trauma) instruments.

---

## Quick Start

Run the complete trauma analysis for cohort 11:

```bash
cd /home/jovyan/workspace/unified_trauma_analyzer
python examples/run_analysis_s3.py --cohorts 11
```

**Output**: Results saved to `./s3_analysis_output/`
- `analysis_cohorts_11.csv` - Complete participant dataset
- `analysis_cohorts_11.parquet` - Same data in Parquet format
- `summary_cohorts_11.json` - Summary statistics

---

## Features

### Data Analysis
- **Trauma Categorization**: Classifies trauma narratives into 19 detailed categories
- **CTQ Analysis**: Complete 5-subscale scoring with clinical cutoffs (≥13)
- **Temporal Extraction**: Extracts time-since-trauma and age-at-trauma
- **Demographics Integration**: Merges participant age data

### Data Sources (S3)
- **Trauma Narratives**: RAPS Criterion A descriptions (`rap0` or `q1` column)
- **Life Events**: LEC worst event, timing, and exposure type
- **Childhood Trauma**: CTQ 28-item responses (5 subscales)
- **Demographics**: Participant age, gender, education, etc.

### Output Dataset Columns

Each row = one participant with survey data:

| Column | Description |
|--------|-------------|
| `recipient_id` | Unique participant identifier |
| `cohort` | Study cohort number |
| `session_id` | Session identifier |
| `raps_response` | Trauma description text (RAPS) |
| `lec_worst_event` | Worst event description (LEC) |
| `trauma_category` | Detailed trauma type (19 categories) |
| `trauma_broad_category` | Broad category (e.g., "Violence", "Accident") |
| `category_confidence` | Categorization confidence (0.0-1.0) |
| `meets_criterion_a` | Whether trauma meets DSM-5 PTSD Criterion A |
| `criterion_a_confidence` | Confidence in Criterion A assessment (0.0-1.0) |
| `criterion_a_type` | Type of Criterion A exposure (e.g., "death", "serious_injury") |
| `ctq_total_score` | Total CTQ score (sum of 5 subscales) |
| `ctq_emotional_abuse_score` | Emotional abuse subscale (range: 5-25) |
| `ctq_physical_abuse_score` | Physical abuse subscale (range: 5-25) |
| `ctq_sexual_abuse_score` | Sexual abuse subscale (range: 5-25) |
| `ctq_emotional_neglect_score` | Emotional neglect subscale (range: 5-25) |
| `ctq_physical_neglect_score` | Physical neglect subscale (range: 5-25) |
| `ctq_any_significant` | Any subscale ≥13 (clinical cutoff) |
| `ctq_n_significant_subscales` | Number of subscales ≥13 |
| `time_since_trauma_years` | Years since trauma occurred |
| `age_at_trauma` | Age when trauma occurred |
| `age_at_trauma_calculated` | Whether age_at_trauma was calculated |
| `temporal_method` | Extraction method (e.g., "lec_le20") |
| `temporal_confidence` | Confidence in temporal extraction |

---

## Usage Options

### Analyze Specific Cohorts

```bash
# Single cohort
python examples/run_analysis_s3.py --cohorts 11

# Multiple cohorts
python examples/run_analysis_s3.py --cohorts 11 12

# All cohorts
python examples/run_analysis_s3.py --all-cohorts
```

### Customize Output

```bash
# Custom output directory
python examples/run_analysis_s3.py --cohorts 11 --output ./my_analysis/

# Disable caching (always load fresh from S3)
python examples/run_analysis_s3.py --cohorts 11 --no-cache

# Test mode (only 50 files for quick testing)
python examples/run_analysis_s3.py --cohorts 11 --test-mode
```

### Python API

```python
from unified_trauma_analyzer.data.s3_loader import S3DataLoader
from unified_trauma_analyzer.categorization.trauma_categorizer import TraumaCategorizer
from unified_trauma_analyzer.childhood.ctq_analyzer import CTQAnalyzer

# Load data from S3
loader = S3DataLoader(cache_dir='./cache')
data = loader.load_all(cohort_filter=[11])

# Analyze trauma categories
categorizer = TraumaCategorizer()
for _, row in data['raps'].iterrows():
    result = categorizer.categorize(row['raps_response'])
    print(f"{row['recipient_id']}: {result['detailed_category']}")

# Analyze CTQ
ctq_analyzer = CTQAnalyzer()
subscale_scores = ctq_analyzer.calculate_subscale_scores(data['ctq'])
significant_trauma = ctq_analyzer.identify_significant_trauma(subscale_scores)
```

---

## Package Structure

```
unified_trauma_analyzer/
├── README.md                      # This file
├── HOW_TO_RUN_ANALYSIS.md         # Detailed usage guide
├── S3_LOADER_USAGE.md             # Technical S3 loader documentation
├── setup.py                       # Package installation
├── requirements.txt               # Dependencies
│
├── src/unified_trauma_analyzer/   # Core package
│   ├── data/
│   │   ├── s3_loader.py          # S3 data loader (NEW)
│   │   ├── loader.py             # Legacy Athena loader
│   │   ├── cache_manager.py     # Caching system
│   │   └── validators.py        # Data quality checks
│   │
│   ├── categorization/
│   │   ├── trauma_categorizer.py # 19-category classification
│   │   ├── criterion_a.py        # DSM-5 Criterion A assessment
│   │   └── exposure_classifier.py # LEC exposure type analysis
│   │
│   ├── childhood/
│   │   ├── ctq_analyzer.py       # CTQ 5-subscale scoring
│   │   ├── narrative_detector.py # Text-based childhood detection
│   │   ├── integrator.py         # CTQ + narrative integration
│   │   └── config.py             # CTQ subscale definitions
│   │
│   └── temporal/
│       └── extractor.py          # Time-since-trauma extraction
│
└── examples/                      # Usage examples
    └── run_analysis_s3.py        # Main analysis script
```

---

## 19 Trauma Categories

The categorizer uses keyword matching with **specificity scoring** - when multiple categories match, it selects the one with the longest/most specific keyword match. This ensures accurate categorization even when text contains multiple trauma-related terms.

**Categories:**

1. Sexual Abuse/Molestation
2. Death of Loved One
3. Physical/Domestic Violence
4. Motor Vehicle Accident
5. Medical Emergency/Trauma
6. School/Mass Violence
7. Legal/Workplace Issues
8. Armed Robbery/Crime
9. Natural Disaster
10. Childhood Abuse/Neglect
11. Witnessing Trauma
12. Substance Abuse/Family Issues
13. Military/Combat
14. Animal/Pet Loss
15. Relationship/Divorce Issues
16. Mental Health/Psychological
17. Birth/Pregnancy Trauma
18. Financial/Life Stress
19. Other/Unspecified

**Example**: Text containing both "car accident" (12 chars) and "hit" (3 chars) is categorized as "Motor Vehicle Accident" because it has the more specific match.

---

## DSM-5 Criterion A Assessment

The analyzer automatically assesses whether each trauma description meets **DSM-5 PTSD Criterion A**: exposure to actual or threatened death, serious injury, or sexual violence.

### Criterion A Categories

The assessment identifies 8 types of qualifying exposures:

1. **Death**: Actual death of others (keywords: death, died, killed, murdered, suicide, etc.)
2. **Threatened Death**: Perceived threat of death (keywords: tried to kill, threatened to kill, thought I was going to die, etc.)
3. **Serious Injury**: Severe physical harm (keywords: injured, hospitalized, emergency room, surgery, etc.)
4. **Sexual Violence**: Sexual assault or abuse (keywords: sexual assault, rape, molested, etc.)
5. **Physical Violence**: Physical attacks (keywords: beaten, attacked, choked, stabbed, etc.)
6. **Accident**: Motor vehicle or other accidents (keywords: car accident, crash, collision, etc.)
7. **Disaster**: Natural disasters or fires (keywords: hurricane, tornado, fire, explosion, etc.)
8. **Combat**: Military/war exposure (keywords: combat, war, deployed, etc.)

### Output Fields

- `meets_criterion_a`: Boolean indicating if Criterion A is met
- `criterion_a_confidence`: 0.8-0.9 for positive matches, 0.5 for negative (indicating uncertainty)
- `criterion_a_type`: The primary exposure category matched

**Note**: A "False" result doesn't definitively mean Criterion A is not met—it means the keyword matching didn't find clear indicators. Manual review may be needed for unclear cases.

---

## CTQ Analysis

### 5 Subscales

- **Emotional Abuse (EA)**: 5 items (ctq3, ctq8, ctq14, ctq18, ctq25)
- **Physical Abuse (PA)**: 5 items (ctq9, ctq11, ctq12, ctq15, ctq17)
- **Sexual Abuse (SA)**: 5 items (ctq20, ctq21, ctq23, ctq24, ctq27)
- **Emotional Neglect (EN)**: 5 items - ALL reverse scored
- **Physical Neglect (PN)**: 5 items - 2 reverse scored (ctq2, ctq26)

### Scoring
- **Range**: 5-25 per subscale
- **Clinical Cutoff**: ≥13 indicates significant trauma
- **Total Score**: Sum of all 5 subscales (range: 25-125)

---

## Temporal Information Extraction

The analyzer extracts when trauma occurred using multiple sources:

### Primary Sources (in priority order)
1. **LEC le20 response** - "When did this happen?" (90% confidence)
2. **Trauma narrative text** - Pattern matching (variable confidence)

### Extraction Methods
- Explicit years: "5 years ago", "15 years ago"
- Specific years: "in 2020", "2014"
- Months: "3 months ago" → 0.25 years
- Life stages: "as a child", "in high school"
- Age mentions: "when I was 10", "at age 25"

### Age at Trauma Calculation
- **Direct extraction**: From text (e.g., "when I was 10")
- **Calculated**: `current_age - time_since_trauma_years` (using demographics data)
- **Coverage**: ~75% of participants with trauma narratives

---

## Performance

### Loading Time
- **First run** (no cache): 2-3 minutes (loads from S3)
- **With cache**: ~10-30 seconds
- **Test mode** (50 files): ~10 seconds

### Memory Usage
- Full dataset: ~500MB-1GB
- Test mode: ~50MB

### Optimization
- Early stopping: Stops loading files once all target participants found
- Caching: Subsequent runs use cached data
- Cohort filtering: Only loads data for specified cohorts

---

## Data Quality

### Automatic Validation
- Missing data detection
- Duplicate participant handling
- Column presence verification
- Data type validation

### Coverage Statistics (Typical for Cohort 11)
- **RAPS** (trauma narratives): ~69% of enrolled participants
- **CTQ** (childhood trauma): ~71% of enrolled participants
- **LEC** (life events): ~71% of enrolled participants
- **Temporal info**: ~75% of participants with RAPS data
- **Age at trauma**: ~75% of participants with temporal data

---

## Troubleshooting

### Slow First Run
**Symptom**: Taking several minutes to load data

**Solution**: This is normal for the first run - it's loading 1000+ survey files from S3. Enable caching (default) so subsequent runs are fast:
```bash
python examples/run_analysis_s3.py --cohorts 11  # Uses cache
```

### Empty/Missing Data
**Symptom**: "No RAPS data available" or low participant counts

**Solutions**:
1. Remove `--test-mode` flag to load all files (not just 50)
2. Check you're using cohorts with data (cohorts 5-12)
3. Clear cache if using old data: `rm -rf s3_cache`

### Missing Temporal Data
**Symptom**: `time_since_trauma_years` column has many nulls

**Reason**: Short trauma descriptions without time expressions

**Improvement**: The analyzer now uses LEC le20 data ("When did this happen?") which provides ~75% coverage

---

## Documentation

- **[HOW_TO_RUN_ANALYSIS.md](HOW_TO_RUN_ANALYSIS.md)** - Complete usage guide with all options
- **[S3_LOADER_USAGE.md](S3_LOADER_USAGE.md)** - Technical documentation for S3DataLoader

---

## Version

**Version 2.1.0** - Enhanced Categorization & Data Quality (November 2025)

### What's New in 2.1

✅ **DSM-5 Criterion A Assessment**: Automatic assessment of PTSD Criterion A compliance
✅ **LEC Event Descriptions**: Added `lec_worst_event` column to output dataset
✅ **Improved Categorization**: Enhanced keyword matching with specificity scoring
✅ **Expanded Domestic Violence Detection**: Added 23 keywords for better detection
✅ **Better Accuracy**: Fixed generic keyword issues (e.g., "lost" now context-specific)
✅ **Data Quality Fix**: Resolved duplicate rows caused by demographics data
✅ **Cleaner Codebase**: Removed unnecessary cache files and empty directories

### What's New in 2.0

✅ **S3 Data Source**: Migrated from Athena to direct S3 access
✅ **Improved Performance**: Early stopping optimization (loads only what's needed)
✅ **Enhanced Temporal Extraction**: Uses LEC le20 data (~75% coverage)
✅ **Age Calculation**: Automatically calculates age_at_trauma using demographics
✅ **Multi-Cohort Support**: Works across cohorts 5-12
✅ **Column Compatibility**: Handles both `rap0` and `q1` trauma columns

---

## License

[License information to be added]

---

**Maintained by**: Research Team
**Last Updated**: November 5, 2025
**Status**: Production Ready ✓
