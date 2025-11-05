#!/usr/bin/env python3
"""
Run Complete Trauma Analysis with S3 Data

This script loads data from S3 and runs the complete trauma analysis pipeline.

Usage:
    # Run with default settings (cohorts 11-12, with cache)
    python run_analysis_s3.py

    # Run with specific cohorts
    python run_analysis_s3.py --cohorts 11 12

    # Run with all available cohorts
    python run_analysis_s3.py --all-cohorts

    # Run without cache (slower, but always fresh data)
    python run_analysis_s3.py --no-cache

    # Quick test mode (only 50 files)
    python run_analysis_s3.py --test-mode
"""

import sys
import argparse
from pathlib import Path
import os

# Add src to path (works from unified_trauma_analyzer/ or unified_trauma_analyzer/examples/)
script_dir = Path(__file__).parent.absolute()
if script_dir.name == 'examples':
    package_root = script_dir.parent
else:
    package_root = script_dir
sys.path.insert(0, str(package_root / 'src'))

from unified_trauma_analyzer.data.s3_loader import S3DataLoader
from unified_trauma_analyzer.categorization.trauma_categorizer import TraumaCategorizer
from unified_trauma_analyzer.categorization.criterion_a import CriterionAAssessor
from unified_trauma_analyzer.childhood.ctq_analyzer import CTQAnalyzer
from unified_trauma_analyzer.temporal.extractor import TemporalExtractor
import pandas as pd


def main():
    parser = argparse.ArgumentParser(
        description='Run complete trauma analysis using S3 data',
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )

    parser.add_argument(
        '--cohorts',
        type=int,
        nargs='+',
        default=[11, 12],
        help='Cohort numbers to analyze (default: 11 12)'
    )
    parser.add_argument(
        '--all-cohorts',
        action='store_true',
        help='Analyze all available cohorts (5-12)'
    )
    parser.add_argument(
        '--output',
        type=str,
        default='./s3_analysis_output',
        help='Output directory (default: ./s3_analysis_output)'
    )
    parser.add_argument(
        '--no-cache',
        action='store_true',
        help='Disable caching (slower but always fresh data)'
    )
    parser.add_argument(
        '--test-mode',
        action='store_true',
        help='Test mode: only load 50 files for quick testing'
    )

    args = parser.parse_args()

    # Determine cohorts
    if args.all_cohorts:
        cohorts = [5, 6, 7, 8, 9, 10, 11, 12]
    else:
        cohorts = args.cohorts

    # Setup output directory
    output_dir = Path(args.output)
    output_dir.mkdir(exist_ok=True, parents=True)

    print("=" * 80)
    print("TRAUMA ANALYSIS WITH S3 DATA")
    print("=" * 80)
    print(f"\nCohorts: {cohorts}")
    print(f"Output directory: {output_dir.absolute()}")
    print(f"Cache: {'Disabled' if args.no_cache else 'Enabled'}")
    print(f"Mode: {'TEST (50 files)' if args.test_mode else 'FULL'}")
    print("=" * 80)

    # Step 1: Load data from S3
    print("\n[1/6] Loading data from S3...")
    print("-" * 80)

    loader = S3DataLoader(
        bucket='sandbox-sparvaresh',
        clinical_prefix='testing/clinical/qualtrics/flattened_data/',
        session_summary_path='testing/app_session_processed/session_summary.parquet',
        cache_dir='./s3_cache' if not args.no_cache else None,
        max_files=50 if args.test_mode else None
    )

    data = loader.load_all(cohort_filter=cohorts, force_reload=args.no_cache)

    print(f"\n✓ Data loaded successfully!")
    print(f"  - RAPS: {len(data['raps'])} participants with trauma descriptions")
    print(f"  - LEC: {len(data['lec'])} participants")
    print(f"  - CTQ: {data['ctq']['recipient_id'].nunique()} participants with CTQ data")
    print(f"  - Total participants: {data['cohort_info']['recipient_id'].nunique()}")

    # Step 2: Analyze trauma categories and Criterion A
    print("\n[2/6] Analyzing trauma categories and Criterion A...")
    print("-" * 80)

    if len(data['raps']) > 0:
        categorizer = TraumaCategorizer()
        criterion_a_assessor = CriterionAAssessor()
        trauma_results = []

        for _, row in data['raps'].iterrows():
            category_result = categorizer.categorize(row['raps_response'])
            criterion_a_result = criterion_a_assessor.assess(row['raps_response'])

            trauma_results.append({
                'recipient_id': row['recipient_id'],
                'raps_response': row['raps_response'],
                'trauma_category': category_result['detailed_category'],
                'trauma_broad_category': category_result['broad_category'],
                'category_confidence': category_result['confidence'],
                'keywords_matched': ', '.join(category_result['keywords_matched']),
                'meets_criterion_a': criterion_a_result['meets_criterion_a'],
                'criterion_a_confidence': criterion_a_result['confidence'],
                'criterion_a_type': criterion_a_result['criterion_a_type']
            })

        trauma_df = pd.DataFrame(trauma_results)

        print(f"\n✓ Categorized {len(trauma_df)} trauma descriptions")
        print(f"\nTop 5 trauma categories:")
        top_categories = trauma_df['trauma_category'].value_counts().head(5)
        for i, (cat, count) in enumerate(top_categories.items(), 1):
            print(f"  {i}. {cat}: {count} ({count/len(trauma_df)*100:.1f}%)")

        print(f"\nCriterion A Assessment:")
        meets_count = trauma_df['meets_criterion_a'].sum()
        print(f"  - Meets Criterion A: {meets_count} ({meets_count/len(trauma_df)*100:.1f}%)")
        print(f"  - Does not meet: {len(trauma_df) - meets_count} ({(len(trauma_df) - meets_count)/len(trauma_df)*100:.1f}%)")
    else:
        trauma_df = pd.DataFrame()
        print("  ⚠ No RAPS data available")

    # Step 3: Analyze CTQ (childhood trauma)
    print("\n[3/6] Analyzing CTQ (childhood trauma)...")
    print("-" * 80)

    if len(data['ctq']) > 0:
        ctq_analyzer = CTQAnalyzer()

        # Calculate subscale scores
        ctq_scores = ctq_analyzer.calculate_subscale_scores(data['ctq'])

        # Identify significant trauma
        significant_trauma = ctq_analyzer.identify_significant_trauma(ctq_scores)

        # The identify_significant_trauma method already returns a nice DataFrame
        # Just need to rename columns and reset index
        ctq_results = significant_trauma.reset_index()

        # Rename columns to match expected format
        ctq_results = ctq_results.rename(columns={
            'Emotional Abuse_score': 'ctq_emotional_abuse_score',
            'Physical Abuse_score': 'ctq_physical_abuse_score',
            'Sexual Abuse_score': 'ctq_sexual_abuse_score',
            'Emotional Neglect_score': 'ctq_emotional_neglect_score',
            'Physical Neglect_score': 'ctq_physical_neglect_score',
            'has_any_significant': 'ctq_any_significant',
            'n_significant_subscales': 'ctq_n_significant_subscales',
            'total_ctq_score': 'ctq_total_score'
        })

        # Drop the subscale _significant columns (we only need the scores and summary)
        ctq_results = ctq_results[[col for col in ctq_results.columns if not col.endswith('_significant') or col == 'ctq_any_significant' or col == 'ctq_n_significant_subscales']]

        print(f"\n✓ Analyzed CTQ for {len(ctq_results)} participants")
        print(f"\nCTQ Summary:")
        print(f"  - Mean total score: {ctq_results['ctq_total_score'].mean():.1f}")
        print(f"  - Participants with significant trauma (any subscale ≥13): {ctq_results['ctq_any_significant'].sum()}")

        # Subscale prevalence
        subscale_cols = {
            'emotional_abuse': 'ctq_emotional_abuse_score',
            'physical_abuse': 'ctq_physical_abuse_score',
            'sexual_abuse': 'ctq_sexual_abuse_score',
            'emotional_neglect': 'ctq_emotional_neglect_score',
            'physical_neglect': 'ctq_physical_neglect_score'
        }
        print(f"\nSubscale prevalence (≥13):")
        for name, col in subscale_cols.items():
            count = (ctq_results[col] >= 13).sum()
            pct = count / len(ctq_results) * 100
            print(f"  - {name.replace('_', ' ').title()}: {count} ({pct:.1f}%)")
    else:
        ctq_results = pd.DataFrame()
        print("  ⚠ No CTQ data available")

    # Step 4: Extract temporal information
    print("\n[4/6] Extracting temporal information...")
    print("-" * 80)

    if len(data['raps']) > 0:
        temporal_extractor = TemporalExtractor()
        temporal_results = []

        # Merge RAPS with LEC to get le19 (worst event) and le20 (when did this happen)
        lec_cols = ['recipient_id']
        if 'lec_worst_event' in data['lec'].columns:
            lec_cols.append('lec_worst_event')
        if 'lec_when' in data['lec'].columns:
            lec_cols.append('lec_when')

        raps_with_lec = data['raps'].merge(
            data['lec'][lec_cols],
            on='recipient_id',
            how='left'
        )

        for _, row in raps_with_lec.iterrows():
            # Get le20 response if available
            le20_val = row.get('lec_when', None) if 'lec_when' in row else None

            # Get le19 (worst event description) if available
            lec_event = row.get('lec_worst_event', None) if 'lec_worst_event' in row else None

            temporal_info = temporal_extractor.extract(
                text=row['raps_response'],
                le20_response=le20_val
            )
            temporal_results.append({
                'recipient_id': row['recipient_id'],
                'lec_worst_event': lec_event,
                **temporal_info
            })

        temporal_df = pd.DataFrame(temporal_results)
        extracted_count = temporal_df['time_since_trauma_years'].notna().sum()

        print(f"\n✓ Extracted temporal info for {extracted_count}/{len(temporal_df)} participants ({extracted_count/len(temporal_df)*100:.1f}%)")

        if extracted_count > 0:
            print(f"\nTemporal Statistics:")
            print(f"  - Mean time since trauma: {temporal_df['time_since_trauma_years'].mean():.1f} years")
            print(f"  - Median: {temporal_df['time_since_trauma_years'].median():.1f} years")
            print(f"  - Range: {temporal_df['time_since_trauma_years'].min():.1f} - {temporal_df['time_since_trauma_years'].max():.1f} years")

            # Show extraction methods
            if 'temporal_method' in temporal_df.columns:
                print(f"\nExtraction sources:")
                methods = temporal_df['temporal_method'].value_counts()
                for method, count in methods.items():
                    if pd.notna(method):
                        print(f"  - {method}: {count} ({count/extracted_count*100:.1f}%)")
    else:
        temporal_df = pd.DataFrame()
        print("  ⚠ No RAPS data available for temporal extraction")

    # Step 5: Load demographics and calculate missing age_at_trauma
    print("\n[5/6] Loading demographics and calculating age_at_trauma...")
    print("-" * 80)

    try:
        demographics_df = pd.read_parquet('s3://sandbox-sparvaresh/testing/clinical/demographics/')
        demographics_df = demographics_df.rename(columns={'participant_id': 'recipient_id'})
        demographics_df = demographics_df[['recipient_id', 'age']]

        # Deduplicate demographics (many participants have multiple identical rows)
        demographics_df = demographics_df.drop_duplicates(subset=['recipient_id'], keep='first')

        print(f"  ✓ Loaded demographics for {len(demographics_df)} participants")

        # Merge age into temporal results
        if len(temporal_df) > 0:
            temporal_df = temporal_df.merge(demographics_df, on='recipient_id', how='left')

            # Calculate age_at_trauma where missing but we have time_since_trauma_years and current age
            mask = (
                temporal_df['age_at_trauma'].isna() &
                temporal_df['time_since_trauma_years'].notna() &
                temporal_df['age'].notna()
            )

            if mask.sum() > 0:
                temporal_df.loc[mask, 'age_at_trauma'] = (
                    temporal_df.loc[mask, 'age'] - temporal_df.loc[mask, 'time_since_trauma_years']
                )
                temporal_df.loc[mask, 'age_at_trauma_calculated'] = True
                print(f"  ✓ Calculated age_at_trauma for {mask.sum()} additional participants")

            # Drop the 'age' column (we only needed it for calculation)
            temporal_df = temporal_df.drop('age', axis=1)

            # Show updated stats
            age_at_trauma_count = temporal_df['age_at_trauma'].notna().sum()
            print(f"  ✓ Total with age_at_trauma: {age_at_trauma_count}/{len(temporal_df)} ({age_at_trauma_count/len(temporal_df)*100:.1f}%)")

    except Exception as e:
        print(f"  ⚠ Could not load demographics: {e}")

    # Step 6: Combine results and export
    print("\n[6/6] Combining results and exporting...")
    print("-" * 80)

    # Start with participants who have actual survey data
    # Get unique recipient_ids from RAPS, LEC, or CTQ
    participants_with_data = set()
    if len(data['raps']) > 0:
        participants_with_data.update(data['raps']['recipient_id'].unique())
    if len(data['lec']) > 0:
        participants_with_data.update(data['lec']['recipient_id'].unique())
    if len(data['ctq']) > 0:
        participants_with_data.update(data['ctq']['recipient_id'].unique())

    if len(participants_with_data) == 0:
        print("\n  ⚠ No participants with survey data found!")
        final_dataset = pd.DataFrame()
    else:
        print(f"    Found {len(participants_with_data)} participants with survey data")

        # Start with cohort info, but only for participants with data
        final_dataset = data['cohort_info'][
            data['cohort_info']['recipient_id'].isin(participants_with_data)
        ].copy()

        # Merge trauma categories and Criterion A
        if len(trauma_df) > 0:
            final_dataset = final_dataset.merge(
                trauma_df[['recipient_id', 'raps_response', 'trauma_category',
                          'trauma_broad_category', 'category_confidence',
                          'meets_criterion_a', 'criterion_a_confidence', 'criterion_a_type']],
                on='recipient_id',
                how='left'
            )

        # Merge CTQ results
        if len(ctq_results) > 0:
            final_dataset = final_dataset.merge(ctq_results, on='recipient_id', how='left')

        # Merge temporal information (including LEC worst event description)
        if len(temporal_df) > 0:
            temporal_cols = ['recipient_id', 'time_since_trauma_years', 'age_at_trauma',
                            'temporal_method', 'temporal_confidence']
            if 'lec_worst_event' in temporal_df.columns:
                temporal_cols.append('lec_worst_event')

            final_dataset = final_dataset.merge(
                temporal_df[temporal_cols],
                on='recipient_id',
                how='left'
            )

    # Only export if we have data
    if len(final_dataset) == 0:
        print("\n  ⚠ No data to export (no participants completed surveys)")
        return

    # Export as CSV
    csv_path = output_dir / f"analysis_cohorts_{'_'.join(map(str, cohorts))}.csv"
    final_dataset.to_csv(csv_path, index=False)
    print(f"\n✓ Saved CSV: {csv_path}")

    # Export as Parquet
    parquet_path = output_dir / f"analysis_cohorts_{'_'.join(map(str, cohorts))}.parquet"
    final_dataset.to_parquet(parquet_path, index=False)
    print(f"✓ Saved Parquet: {parquet_path}")

    # Create summary statistics
    summary = {
        'cohorts': cohorts,
        'total_participants': len(final_dataset),
        'participants_with_raps': final_dataset['raps_response'].notna().sum() if 'raps_response' in final_dataset else 0,
        'participants_with_ctq': final_dataset['ctq_total_score'].notna().sum() if 'ctq_total_score' in final_dataset else 0,
        'participants_with_temporal': final_dataset['time_since_trauma_years'].notna().sum() if 'time_since_trauma_years' in final_dataset else 0,
    }

    if len(trauma_df) > 0:
        summary['top_trauma_categories'] = trauma_df['trauma_category'].value_counts().head(10).to_dict()

    if len(ctq_results) > 0:
        summary['ctq_significant_trauma'] = int(ctq_results['ctq_any_significant'].sum())

    # Save summary as JSON
    import json

    # Convert numpy types to Python types for JSON serialization
    def convert_to_python_types(obj):
        if isinstance(obj, dict):
            return {k: convert_to_python_types(v) for k, v in obj.items()}
        elif isinstance(obj, list):
            return [convert_to_python_types(item) for item in obj]
        elif hasattr(obj, 'item'):  # numpy types
            return obj.item()
        else:
            return obj

    summary = convert_to_python_types(summary)

    summary_path = output_dir / f"summary_cohorts_{'_'.join(map(str, cohorts))}.json"
    with open(summary_path, 'w') as f:
        json.dump(summary, f, indent=2)
    print(f"✓ Saved summary: {summary_path}")

    # Final summary
    print("\n" + "=" * 80)
    print("ANALYSIS COMPLETE!")
    print("=" * 80)
    print(f"\nFinal Dataset (participants with survey data only):")
    print(f"  - Participants: {len(final_dataset)}")
    print(f"  - Columns: {len(final_dataset.columns)}")
    print(f"  - With RAPS (trauma descriptions): {summary['participants_with_raps']}")
    print(f"  - With CTQ scores: {summary['participants_with_ctq']}")
    print(f"  - With temporal info: {summary['participants_with_temporal']}")

    print(f"\nFiles saved to: {output_dir.absolute()}")
    print(f"\nColumn Guide:")
    print(f"  - recipient_id: Unique participant identifier")
    print(f"  - cohort: Study cohort number")
    print(f"  - raps_response: Trauma description text (RAPS)")
    print(f"  - lec_worst_event: Worst event description (LEC)")
    print(f"  - trauma_category: Detailed trauma type")
    print(f"  - trauma_broad_category: Broad trauma category")
    print(f"  - meets_criterion_a: Whether trauma meets DSM-5 Criterion A")
    print(f"  - criterion_a_confidence: Confidence in Criterion A assessment")
    print(f"  - criterion_a_type: Type of Criterion A exposure")
    print(f"  - ctq_total_score: Total CTQ score")
    print(f"  - ctq_*_score: CTQ subscale scores")
    print(f"  - time_since_trauma_years: Years since trauma")
    print(f"  - age_at_trauma: Age when trauma occurred")

    print("\n" + "=" * 80)


if __name__ == '__main__':
    main()
