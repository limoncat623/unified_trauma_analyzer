"""
Data Validators Module

Validates data quality and integrity.
"""

from typing import Dict, List, Any
import pandas as pd
import warnings


class DataValidator:
    """
    Validate loaded trauma assessment data.

    Checks for:
    - Missing data
    - Duplicate participants
    - Invalid responses
    - Data completeness
    """

    def validate_all(self, data: Dict[str, pd.DataFrame]) -> Dict[str, Any]:
        """
        Validate all loaded data sources.

        Args:
            data: Dictionary of loaded DataFrames

        Returns:
            Validation results with warnings and statistics
        """
        results = {
            'has_warnings': False,
            'warnings': [],
            'statistics': {}
        }

        # Validate each data source
        if 'raps' in data:
            raps_validation = self.validate_raps(data['raps'])
            results['statistics']['raps'] = raps_validation
            if raps_validation['warnings']:
                results['has_warnings'] = True
                results['warnings'].extend(raps_validation['warnings'])

        if 'lec' in data:
            lec_validation = self.validate_lec(data['lec'])
            results['statistics']['lec'] = lec_validation
            if lec_validation['warnings']:
                results['has_warnings'] = True
                results['warnings'].extend(lec_validation['warnings'])

        if 'ctq' in data:
            ctq_validation = self.validate_ctq(data['ctq'])
            results['statistics']['ctq'] = ctq_validation
            if ctq_validation['warnings']:
                results['has_warnings'] = True
                results['warnings'].extend(ctq_validation['warnings'])

        return results

    def validate_raps(self, data: pd.DataFrame) -> Dict[str, Any]:
        """
        Validate RAPS data.

        Args:
            data: RAPS DataFrame

        Returns:
            Validation results
        """
        results = {
            'n_participants': len(data),
            'warnings': []
        }

        if len(data) == 0:
            results['warnings'].append("RAPS: No data loaded")
            return results

        # Check for missing responses
        missing = data['raps_response'].isna().sum()
        if missing > 0:
            results['warnings'].append(f"RAPS: {missing} missing responses")

        # Check for very short responses (likely incomplete)
        if 'raps_response' in data.columns:
            short_responses = data['raps_response'].str.len() < 10
            n_short = short_responses.sum()
            if n_short > 0:
                results['warnings'].append(f"RAPS: {n_short} very short responses (<10 characters)")

        results['n_missing'] = missing
        results['mean_response_length'] = data['raps_response'].str.len().mean()

        return results

    def validate_lec(self, data: pd.DataFrame) -> Dict[str, Any]:
        """
        Validate LEC data.

        Args:
            data: LEC DataFrame

        Returns:
            Validation results
        """
        results = {
            'n_participants': len(data),
            'warnings': []
        }

        if len(data) == 0:
            results['warnings'].append("LEC: No data loaded")
            return results

        # Check for expected columns
        expected_cols = ['lec_worst_event', 'lec_when', 'lec_exposure_type']
        for col in expected_cols:
            if col in data.columns:
                missing = data[col].isna().sum()
                if missing > 0:
                    results['warnings'].append(f"LEC: {missing} missing {col}")
                results[f'{col}_missing'] = missing
            else:
                results['warnings'].append(f"LEC: Column {col} not found")

        return results

    def validate_ctq(self, data: pd.DataFrame) -> Dict[str, Any]:
        """
        Validate CTQ data.

        Args:
            data: CTQ DataFrame

        Returns:
            Validation results
        """
        results = {
            'n_participants': data['recipient_id'].nunique() if len(data) > 0 else 0,
            'n_items': len(data),
            'warnings': []
        }

        if len(data) == 0:
            results['warnings'].append("CTQ: No data loaded")
            return results

        # Check for expected number of items per participant (should be 28 items)
        items_per_participant = data.groupby('recipient_id').size()
        incomplete = (items_per_participant < 28).sum()
        if incomplete > 0:
            results['warnings'].append(f"CTQ: {incomplete} participants with incomplete responses (<28 items)")

        results['mean_items_per_participant'] = items_per_participant.mean()

        # Check for invalid responses (should be 1-5)
        if 'user_response' in data.columns:
            data_numeric = pd.to_numeric(data['user_response'], errors='coerce')
            invalid = ((data_numeric < 1) | (data_numeric > 5)).sum()
            if invalid > 0:
                results['warnings'].append(f"CTQ: {invalid} responses outside valid range (1-5)")

        return results

    def check_participant_overlap(self, data: Dict[str, pd.DataFrame]) -> Dict[str, Any]:
        """
        Check participant overlap across data sources.

        Args:
            data: Dictionary of loaded DataFrames

        Returns:
            Overlap statistics
        """
        # Get participant sets
        raps_ids = set(data['raps']['recipient_id']) if 'raps' in data and len(data['raps']) > 0 else set()
        lec_ids = set(data['lec']['recipient_id']) if 'lec' in data and len(data['lec']) > 0 else set()
        ctq_ids = set(data['ctq']['recipient_id'].unique()) if 'ctq' in data and len(data['ctq']) > 0 else set()

        # Calculate overlaps
        all_ids = raps_ids | lec_ids | ctq_ids
        raps_lec = raps_ids & lec_ids
        raps_ctq = raps_ids & ctq_ids
        lec_ctq = lec_ids & ctq_ids
        all_three = raps_ids & lec_ids & ctq_ids

        return {
            'total_unique_participants': len(all_ids),
            'raps_only': len(raps_ids - lec_ids - ctq_ids),
            'lec_only': len(lec_ids - raps_ids - ctq_ids),
            'ctq_only': len(ctq_ids - raps_ids - lec_ids),
            'raps_and_lec': len(raps_lec),
            'raps_and_ctq': len(raps_ctq),
            'lec_and_ctq': len(lec_ctq),
            'all_three': len(all_three),
        }
