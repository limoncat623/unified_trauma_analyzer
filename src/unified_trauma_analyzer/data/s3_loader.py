"""
S3 Data Loader Module

Handles loading RAPS, LEC, and CTQ data from S3 (replacing Athena).
Includes caching, deduplication, and data validation.
"""

from typing import Dict, List, Optional
import pandas as pd
import boto3
import io
import warnings
from pathlib import Path

from unified_trauma_analyzer.data.cache_manager import CacheManager
from unified_trauma_analyzer.data.validators import DataValidator


class S3DataLoader:
    """
    Load trauma assessment data from S3.

    Handles:
    - RAPS Criterion A trauma descriptions (from rap0 column)
    - LEC worst event (le19), timing (le20), and exposure type (le21_*)
    - CTQ item-level responses (ctq1_1 through ctq28_1)
    - Cohort filtering (from session_summary)
    - Data caching
    - Deduplication
    """

    def __init__(
        self,
        bucket: str = 'sandbox-sparvaresh',
        clinical_prefix: str = 'testing/clinical/qualtrics/flattened_data/',
        session_summary_path: str = 'testing/app_session_processed/session_summary.parquet',
        cache_dir: Optional[str] = None,
        aws_region: str = 'us-east-1',
        max_files: Optional[int] = None
    ):
        """
        Initialize S3 data loader.

        Args:
            bucket: S3 bucket name
            clinical_prefix: S3 prefix for clinical/qualtrics data
            session_summary_path: S3 path to session_summary.parquet
            cache_dir: Directory for caching (None = no caching)
            aws_region: AWS region
            max_files: Maximum number of files to load (for testing, None = all files)
        """
        self.bucket = bucket
        self.clinical_prefix = clinical_prefix
        self.session_summary_path = session_summary_path
        self.aws_region = aws_region
        self.max_files = max_files

        self.s3_client = boto3.client('s3', region_name=aws_region)
        self.cache_manager = CacheManager(cache_dir) if cache_dir else None
        self.validator = DataValidator()

    def load_all(
        self,
        cohort_filter: Optional[List[int]] = None,
        force_reload: bool = False
    ) -> Dict[str, pd.DataFrame]:
        """
        Load all data sources from S3.

        Args:
            cohort_filter: List of cohort numbers to include
            force_reload: Bypass cache and reload from S3

        Returns:
            Dictionary with keys: 'raps', 'lec', 'ctq', 'cohort_info'
        """
        print("Loading data sources from S3...")

        data = {}

        # Load cohort information first
        print("  [1/4] Loading cohort information...")
        data['cohort_info'] = self.load_cohort_info(cohort_filter, force_reload)

        # Load clinical data once (for RAPS, LEC, CTQ)
        print("  [2/4] Loading clinical survey data from S3...")
        clinical_df = self._load_clinical_data(cohort_filter, force_reload, self.max_files)

        # Extract RAPS data
        print("  [3/4] Extracting RAPS Criterion A data...")
        data['raps'] = self._extract_raps_data(clinical_df)

        # Extract LEC data
        print("  [4/4] Extracting LEC data...")
        data['lec'] = self._extract_lec_data(clinical_df)

        # Extract CTQ data
        print("  [5/5] Extracting CTQ data...")
        data['ctq'] = self._extract_ctq_data(clinical_df)

        # Validate loaded data
        print("\nValidating data quality...")
        validation_results = self.validator.validate_all(data)

        if validation_results['has_warnings']:
            print("⚠ Data quality warnings detected. See validation results.")

        # Print summary
        print(f"\nData Summary:")
        print(f"  - RAPS: {data['raps']['recipient_id'].nunique() if len(data['raps']) > 0 else 0} participants")
        print(f"  - LEC: {data['lec']['recipient_id'].nunique() if len(data['lec']) > 0 else 0} participants")
        print(f"  - CTQ: {data['ctq']['recipient_id'].nunique() if len(data['ctq']) > 0 else 0} participants ({len(data['ctq'])} item responses)")

        return data

    def load_cohort_info(
        self,
        cohort_filter: Optional[List[int]] = None,
        force_reload: bool = False
    ) -> pd.DataFrame:
        """
        Load cohort information from session_summary.parquet.

        Args:
            cohort_filter: List of cohort numbers to include
            force_reload: Bypass cache

        Returns:
            DataFrame with cohort info per participant
        """
        cache_key = f"s3_cohort_info_{cohort_filter}"

        if not force_reload and self.cache_manager:
            cached = self.cache_manager.load(cache_key)
            if cached is not None:
                return cached

        try:
            # Load session_summary from S3
            s3_path = f"s3://{self.bucket}/{self.session_summary_path}"
            session_df = pd.read_parquet(s3_path)

            # Apply cohort filter if specified
            if cohort_filter:
                session_df = session_df[session_df['cohort'].isin(cohort_filter)]

            # Select relevant columns
            cohort_info = session_df[[
                'recipient_id',
                'cohort',
                'session_id',
                'session_configuration_uuid'
            ]].copy()

            # Deduplicate (keep one row per recipient)
            cohort_info = cohort_info.drop_duplicates(subset=['recipient_id'], keep='first')

            if self.cache_manager:
                self.cache_manager.save(cache_key, cohort_info)

            return cohort_info

        except Exception as e:
            warnings.warn(f"Error loading cohort info from S3: {str(e)}")
            return pd.DataFrame()

    def _load_clinical_data(
        self,
        cohort_filter: Optional[List[int]] = None,
        force_reload: bool = False,
        max_files: Optional[int] = None
    ) -> pd.DataFrame:
        """
        Load clinical survey data from S3 (flattened_data).

        OPTIMIZED: Loads session_summary first to get target participants,
        then only processes files until all participants are found.

        Args:
            cohort_filter: List of cohort numbers to include
            force_reload: Bypass cache
            max_files: Maximum number of files to load (for testing)

        Returns:
            Combined DataFrame with all survey responses
        """
        cache_key = f"s3_clinical_data_{cohort_filter}"

        if not force_reload and self.cache_manager:
            cached = self.cache_manager.load(cache_key)
            if cached is not None:
                return cached

        try:
            # OPTIMIZATION: Load session_summary FIRST to get target participants
            print(f"    Loading session_summary to identify target participants...")
            session_df = self.load_cohort_info(cohort_filter=cohort_filter, force_reload=force_reload)

            if len(session_df) == 0:
                warnings.warn("No participants found in session_summary for specified cohorts")
                return pd.DataFrame()

            # Get the set of target iid values (participant IDs we're looking for)
            target_iids = set(session_df['recipient_id'].unique())
            print(f"    Target: {len(target_iids)} participants in cohort(s) {cohort_filter}")

            # List all parquet files in the clinical data location
            paginator = self.s3_client.get_paginator('list_objects_v2')
            pages = paginator.paginate(Bucket=self.bucket, Prefix=self.clinical_prefix)

            dfs = []
            file_count = 0
            found_iids = set()

            print(f"    Loading clinical files (will stop when all participants found)...")

            for page in pages:
                for obj in page.get('Contents', []):
                    key = obj['Key']
                    if key.endswith('.parquet') and not key.endswith('/'):
                        try:
                            # Read parquet file
                            obj_data = self.s3_client.get_object(Bucket=self.bucket, Key=key)
                            df = pd.read_parquet(io.BytesIO(obj_data['Body'].read()))

                            # OPTIMIZATION: Only keep rows for target participants
                            if 'iid' in df.columns:
                                df_filtered = df[df['iid'].isin(target_iids)]
                                if len(df_filtered) > 0:
                                    dfs.append(df_filtered)
                                    found_iids.update(df_filtered['iid'].unique())
                            else:
                                dfs.append(df)  # No iid column, keep it

                            file_count += 1

                            if file_count % 100 == 0:
                                coverage = len(found_iids) / len(target_iids) * 100 if target_iids else 0
                                print(f"    Loaded {file_count} files... Found {len(found_iids)}/{len(target_iids)} participants ({coverage:.1f}%)")

                            # OPTIMIZATION: Stop early if we've found all participants
                            if not max_files and len(found_iids) >= len(target_iids):
                                print(f"    ✓ Found all {len(target_iids)} participants after {file_count} files (skipping remaining files)")
                                break

                        except Exception as e:
                            warnings.warn(f"Error reading {key}: {str(e)}")
                            continue

                        # Stop if max_files reached (for testing)
                        if max_files and file_count >= max_files:
                            break

                # Break outer loop if we found everyone
                if not max_files and len(found_iids) >= len(target_iids):
                    break

                if max_files and file_count >= max_files:
                    break

            if not dfs:
                warnings.warn("No clinical data files found in S3")
                return pd.DataFrame()

            # Combine all dataframes
            print(f"    Combining {len(dfs)} filtered dataframes...")
            clinical_df = pd.concat(dfs, ignore_index=True)

            # Join with session data to get cohort and recipient_id
            # clinical_df has 'iid', session_df has 'recipient_id'
            clinical_df = clinical_df.merge(
                session_df[['recipient_id', 'cohort', 'session_id']],
                left_on='iid',
                right_on='recipient_id',
                how='inner'
            )

            print(f"    Final: {len(clinical_df)} rows, {clinical_df['recipient_id'].nunique()} participants from {file_count} files")

            if self.cache_manager:
                self.cache_manager.save(cache_key, clinical_df)

            return clinical_df

        except Exception as e:
            warnings.warn(f"Error loading clinical data from S3: {str(e)}")
            return pd.DataFrame()

    def _extract_raps_data(self, clinical_df: pd.DataFrame) -> pd.DataFrame:
        """
        Extract RAPS Criterion A data from clinical DataFrame.

        NOTE: Different cohorts use different column names:
        - Cohorts 5-6: use 'rap0'
        - Cohorts 7-12: use 'q1'

        Args:
            clinical_df: Combined clinical data

        Returns:
            DataFrame with RAPS responses (long format)
        """
        # Determine which column to use for trauma narrative
        trauma_col = None
        if 'rap0' in clinical_df.columns and clinical_df['rap0'].notna().sum() > 0:
            trauma_col = 'rap0'
        elif 'q1' in clinical_df.columns and clinical_df['q1'].notna().sum() > 0:
            trauma_col = 'q1'

        if trauma_col is None:
            warnings.warn("No trauma narrative column found (checked rap0 and q1)")
            return pd.DataFrame(columns=['recipient_id', 'raps_response'])

        # Extract trauma description and recipient_id
        raps = clinical_df[['recipient_id', trauma_col]].copy()
        raps = raps.rename(columns={trauma_col: 'raps_response'})

        # Remove nulls and empty strings
        raps = raps[raps['raps_response'].notna()]
        raps = raps[raps['raps_response'].astype(str).str.strip() != '']

        # Deduplicate (keep first response per participant)
        raps = raps.drop_duplicates(subset=['recipient_id'], keep='first')

        return raps

    def _extract_lec_data(self, clinical_df: pd.DataFrame) -> pd.DataFrame:
        """
        Extract LEC data (le19, le20, le21_*) from clinical DataFrame.

        Args:
            clinical_df: Combined clinical data

        Returns:
            DataFrame with LEC data (wide format)
        """
        # Check for required columns
        required_cols = ['recipient_id']
        lec_cols = ['le19', 'le20']
        le21_cols = [col for col in clinical_df.columns if col.startswith('le21_')]

        available_cols = required_cols + [col for col in lec_cols if col in clinical_df.columns]
        available_cols += le21_cols

        if len(available_cols) <= 1:
            warnings.warn("LEC columns not found in clinical data")
            return pd.DataFrame(columns=['recipient_id'])

        # Extract LEC columns
        lec = clinical_df[available_cols].copy()

        # Deduplicate (keep first response per participant)
        lec = lec.drop_duplicates(subset=['recipient_id'], keep='first')

        # Rename columns for clarity
        column_mapping = {
            'le19': 'lec_worst_event',
            'le20': 'lec_when',
            'le21_1': 'lec_exposure_type'
        }
        lec = lec.rename(columns={k: v for k, v in column_mapping.items() if k in lec.columns})

        # If multiple le21_* columns exist, combine them (comma-separated)
        le21_present = [col for col in lec.columns if col.startswith('le21_')]
        if len(le21_present) > 1:
            # Combine non-null values into a comma-separated string
            lec['lec_exposure_type_all'] = lec[le21_present].apply(
                lambda row: ','.join([str(v) for v in row if pd.notna(v)]),
                axis=1
            )

        return lec

    def _extract_ctq_data(self, clinical_df: pd.DataFrame) -> pd.DataFrame:
        """
        Extract CTQ data (ctq1_1 through ctq28_1) from clinical DataFrame.

        Args:
            clinical_df: Combined clinical data

        Returns:
            DataFrame with CTQ responses (long format for compatibility)
        """
        # Find all CTQ columns (ctq1_1 through ctq28_1)
        ctq_cols = [col for col in clinical_df.columns if col.startswith('ctq') and col.endswith('_1')]

        if not ctq_cols:
            warnings.warn("CTQ columns not found in clinical data")
            return pd.DataFrame(columns=['recipient_id', 'variable_name', 'user_response'])

        # Extract CTQ columns + recipient_id
        ctq_wide = clinical_df[['recipient_id'] + ctq_cols].copy()

        # Deduplicate (keep first response per participant)
        ctq_wide = ctq_wide.drop_duplicates(subset=['recipient_id'], keep='first')

        # Convert from wide to long format (for compatibility with existing analyzers)
        ctq_long = ctq_wide.melt(
            id_vars=['recipient_id'],
            value_vars=ctq_cols,
            var_name='variable_name',
            value_name='user_response'
        )

        # Keep variable names as-is (ctq1_1, ctq2_1, etc.) - CTQAnalyzer expects them with suffix

        # Remove nulls
        ctq_long = ctq_long[ctq_long['user_response'].notna()]

        return ctq_long

    def get_load_summary(self, data: Dict[str, pd.DataFrame]) -> Dict[str, any]:
        """
        Get summary of loaded data.

        Args:
            data: Dictionary of loaded DataFrames

        Returns:
            Summary statistics
        """
        summary = {}

        for key, df in data.items():
            if 'recipient_id' in df.columns:
                summary[key] = {
                    'n_rows': len(df),
                    'n_participants': df['recipient_id'].nunique(),
                    'columns': list(df.columns)
                }

        return summary
