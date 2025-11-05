"""
Data Loader Module

Handles loading RAPS, LEC, and CTQ data from AWS Athena.
Includes caching, deduplication, and data validation.
"""

from typing import Dict, List, Optional
import pandas as pd
import awswrangler as wr
import warnings
from pathlib import Path

from unified_trauma_analyzer.data.cache_manager import CacheManager
from unified_trauma_analyzer.data.validators import DataValidator


class DataLoader:
    """
    Load trauma assessment data from AWS Athena.

    Handles:
    - RAPS Criterion A trauma descriptions
    - LEC worst event (LE19), timing (LE20), and exposure type (LE21)
    - CTQ item-level responses
    - Cohort filtering
    - Data caching
    - Deduplication
    """

    def __init__(self, database: str = 'data_quality', cache_dir: Optional[str] = None):
        """
        Initialize data loader.

        Args:
            database: AWS Athena database name
            cache_dir: Directory for caching (None = no caching)
        """
        self.database = database
        self.cache_manager = CacheManager(cache_dir) if cache_dir else None
        self.validator = DataValidator()

    def load_all(self,
                 cohort_filter: Optional[List[int]] = None,
                 force_reload: bool = False) -> Dict[str, pd.DataFrame]:
        """
        Load all data sources.

        Args:
            cohort_filter: List of cohort numbers to include
            force_reload: Bypass cache and reload from database

        Returns:
            Dictionary with keys: 'raps', 'lec', 'ctq', 'cohort_info'
        """
        print("Loading data sources...")

        data = {}

        # Load cohort information first
        print("  [1/4] Loading cohort information...")
        data['cohort_info'] = self.load_cohort_info(cohort_filter, force_reload)

        # Load RAPS data
        print("  [2/4] Loading RAPS Criterion A data...")
        data['raps'] = self.load_raps_criterion_a(cohort_filter, force_reload)

        # Load LEC data
        print("  [3/4] Loading LEC data...")
        data['lec'] = self.load_lec_data(cohort_filter, force_reload)

        # Load CTQ data
        print("  [4/4] Loading CTQ data...")
        data['ctq'] = self.load_ctq_data(cohort_filter, force_reload)

        # Validate loaded data
        print("\nValidating data quality...")
        validation_results = self.validator.validate_all(data)

        if validation_results['has_warnings']:
            print("⚠ Data quality warnings detected. See validation results.")

        # Print clear summary with participant counts (not row counts)
        print(f"\nData Summary:")
        print(f"  - RAPS: {data['raps']['recipient_id'].nunique() if len(data['raps']) > 0 else 0} participants")
        print(f"  - LEC: {data['lec']['recipient_id'].nunique() if len(data['lec']) > 0 else 0} participants")
        print(f"  - CTQ: {data['ctq']['recipient_id'].nunique() if len(data['ctq']) > 0 else 0} participants ({len(data['ctq'])} item responses)")

        return data

    def load_cohort_info(self,
                        cohort_filter: Optional[List[int]] = None,
                        force_reload: bool = False) -> pd.DataFrame:
        """
        Load cohort information for participants.

        Args:
            cohort_filter: List of cohort numbers to include
            force_reload: Bypass cache

        Returns:
            DataFrame with cohort info per participant
        """
        cache_key = f"cohort_info_{cohort_filter}"

        if not force_reload and self.cache_manager:
            cached = self.cache_manager.load(cache_key)
            if cached is not None:
                return cached

        # Build cohort filter condition
        cohort_condition = ""
        if cohort_filter:
            cohort_list = ','.join(map(str, cohort_filter))
            cohort_condition = f"AND cohort IN ({cohort_list})"

        query = f"""
        SELECT DISTINCT
            recipient_id,
            cohort,
            user_name,
            session_id,
            study_location
        FROM {self.database}.master_query_session_completion_check
        WHERE study_location = 'Messy Prototyping'
        AND problem = 'none'
        {cohort_condition}
        ORDER BY cohort, recipient_id
        """

        try:
            data = wr.athena.read_sql_query(query, database=self.database)

            if self.cache_manager:
                self.cache_manager.save(cache_key, data)

            return data

        except Exception as e:
            warnings.warn(f"Error loading cohort info: {str(e)}")
            return pd.DataFrame()

    def load_raps_criterion_a(self,
                              cohort_filter: Optional[List[int]] = None,
                              force_reload: bool = False) -> pd.DataFrame:
        """
        Load RAPS Criterion A trauma descriptions.

        Args:
            cohort_filter: List of cohort numbers to include
            force_reload: Bypass cache

        Returns:
            DataFrame with RAPS trauma descriptions
        """
        cache_key = f"raps_criterion_a_{cohort_filter}"

        if not force_reload and self.cache_manager:
            cached = self.cache_manager.load(cache_key)
            if cached is not None:
                return cached

        # Build cohort filter
        cohort_condition = ""
        if cohort_filter:
            cohort_list = ','.join(map(str, cohort_filter))
            cohort_condition = f"AND c.cohort IN ({cohort_list})"

        query = f"""
        SELECT
            r.recipient_id,
            r.user_response as raps_response,
            r.symptom_name,
            r.criterion_category
        FROM {self.database}.mp_raps_surveys r
        INNER JOIN {self.database}.master_query_session_completion_check c
            ON r.recipient_id = c.recipient_id
        WHERE r.criterion_category = 'A'
        AND r.symptom_name = 'Exposure to actual or threatened death, serious injury, or sexual violence'
        AND r.user_response IS NOT NULL
        AND TRIM(r.user_response) != ''
        AND c.study_location = 'Messy Prototyping'
        AND c.problem = 'none'
        {cohort_condition}
        ORDER BY r.recipient_id
        """

        try:
            data = wr.athena.read_sql_query(query, database=self.database)

            # Deduplicate (keep latest response per participant)
            data = data.drop_duplicates(subset=['recipient_id'], keep='last')

            if self.cache_manager:
                self.cache_manager.save(cache_key, data)

            return data

        except Exception as e:
            warnings.warn(f"Error loading RAPS data: {str(e)}")
            return pd.DataFrame()

    def load_lec_data(self,
                     cohort_filter: Optional[List[int]] = None,
                     force_reload: bool = False) -> pd.DataFrame:
        """
        Load LEC worst event (LE19), timing (LE20), and exposure (LE21).

        Args:
            cohort_filter: List of cohort numbers to include
            force_reload: Bypass cache

        Returns:
            DataFrame with LEC data (wide format)
        """
        cache_key = f"lec_data_{cohort_filter}"

        if not force_reload and self.cache_manager:
            cached = self.cache_manager.load(cache_key)
            if cached is not None:
                return cached

        # Build cohort filter
        cohort_condition = ""
        if cohort_filter:
            cohort_list = ','.join(map(str, cohort_filter))
            cohort_condition = f"AND c.cohort IN ({cohort_list})"

        query = f"""
        SELECT
            l.recipient_id,
            l.variable_name,
            l.user_response,
            ROW_NUMBER() OVER (PARTITION BY l.recipient_id, l.variable_name ORDER BY l.user_response DESC) as rn
        FROM {self.database}.qualtrics_surveys_mp l
        INNER JOIN {self.database}.master_query_session_completion_check c
            ON l.recipient_id = c.recipient_id
        WHERE LOWER(l.variable_name) IN ('le19', 'le20', 'le21')
        AND l.user_response IS NOT NULL
        AND TRIM(l.user_response) != ''
        AND c.study_location = 'Messy Prototyping'
        AND c.problem = 'none'
        {cohort_condition}
        """

        try:
            data = wr.athena.read_sql_query(query, database=self.database)

            # Deduplicate (keep first response)
            data = data[data['rn'] == 1].drop('rn', axis=1)

            # Pivot to wide format
            if len(data) > 0:
                data = data.pivot(
                    index='recipient_id',
                    columns='variable_name',
                    values='user_response'
                ).reset_index()
                data.columns.name = None

                # Rename columns for clarity
                column_mapping = {
                    'le19': 'lec_worst_event',
                    'le20': 'lec_when',
                    'le21': 'lec_exposure_type'
                }
                data = data.rename(columns={k: v for k, v in column_mapping.items() if k in data.columns})

            if self.cache_manager:
                self.cache_manager.save(cache_key, data)

            return data

        except Exception as e:
            warnings.warn(f"Error loading LEC data: {str(e)}")
            return pd.DataFrame()

    def load_ctq_data(self,
                     cohort_filter: Optional[List[int]] = None,
                     force_reload: bool = False) -> pd.DataFrame:
        """
        Load CTQ item-level responses.

        Args:
            cohort_filter: List of cohort numbers to include
            force_reload: Bypass cache

        Returns:
            DataFrame with CTQ item responses (long format)
        """
        cache_key = f"ctq_data_{cohort_filter}"

        if not force_reload and self.cache_manager:
            cached = self.cache_manager.load(cache_key)
            if cached is not None:
                return cached

        # Build cohort filter
        cohort_condition = ""
        if cohort_filter:
            cohort_list = ','.join(map(str, cohort_filter))
            cohort_condition = f"AND c.cohort IN ({cohort_list})"

        query = f"""
        SELECT
            q.recipient_id,
            q.variable_name,
            q.user_response,
            ROW_NUMBER() OVER (PARTITION BY q.recipient_id, q.variable_name ORDER BY q.user_response DESC) as rn
        FROM {self.database}.qualtrics_surveys_mp q
        INNER JOIN {self.database}.master_query_session_completion_check c
            ON q.recipient_id = c.recipient_id
        WHERE q.survey_type = 'CTQ'
        AND q.variable_name LIKE 'ctq%'
        AND q.user_response IS NOT NULL
        AND c.study_location = 'Messy Prototyping'
        AND c.problem = 'none'
        {cohort_condition}
        """

        try:
            data = wr.athena.read_sql_query(query, database=self.database)

            # Deduplicate (keep first response)
            if len(data) > 0:
                data = data[data['rn'] == 1].drop('rn', axis=1)

            if self.cache_manager:
                self.cache_manager.save(cache_key, data)

            return data

        except Exception as e:
            warnings.warn(f"Error loading CTQ data: {str(e)}")
            return pd.DataFrame()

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
