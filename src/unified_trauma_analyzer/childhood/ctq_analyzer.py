"""CTQ Analyzer Module - Complete 5-subscale analysis with reverse scoring."""

import pandas as pd
import numpy as np
from typing import Dict, Tuple
from unified_trauma_analyzer.childhood.config import (
    CTQ_SUBSCALES, CTQ_REVERSE_ITEMS, CTQ_CLINICAL_CUTOFF
)


class CTQAnalyzer:
    """Analyze CTQ subscales with proper reverse scoring."""

    def __init__(self):
        self.subscales = CTQ_SUBSCALES
        self.reverse_items = CTQ_REVERSE_ITEMS
        self.cutoff = CTQ_CLINICAL_CUTOFF

    def calculate_subscale_scores(self, data: pd.DataFrame) -> Dict[str, pd.Series]:
        """
        Calculate all 5 CTQ subscale scores with proper reverse scoring.

        Args:
            data: CTQ item-level responses (long format with columns:
                  recipient_id, variable_name, user_response)

        Returns:
            Dictionary with subscale names as keys and Series of scores as values
            Each Series has recipient_id as index and subscale score as value
        """
        if data.empty:
            return {}

        subscale_scores = {}

        for subscale_name, items in self.subscales.items():
            # Get data for this subscale
            subscale_data = data[data['variable_name'].isin(items)].copy()
            
            if subscale_data.empty:
                subscale_scores[subscale_name] = pd.Series(dtype=float)
                continue

            # Convert responses to numeric
            subscale_data['response_num'] = pd.to_numeric(
                subscale_data['user_response'], 
                errors='coerce'
            )

            # Apply reverse scoring if needed
            if subscale_name in self.reverse_items:
                reverse_items_list = self.reverse_items[subscale_name]
                reverse_mask = subscale_data['variable_name'].isin(reverse_items_list)
                
                # Reverse score: 6 - response (converts 1-5 scale)
                subscale_data.loc[reverse_mask, 'score'] = (
                    6 - subscale_data.loc[reverse_mask, 'response_num']
                )
                subscale_data.loc[~reverse_mask, 'score'] = (
                    subscale_data.loc[~reverse_mask, 'response_num']
                )
            else:
                # No reverse scoring needed
                subscale_data['score'] = subscale_data['response_num']

            # Sum scores per participant (should be 5 items per subscale)
            scores = subscale_data.groupby('recipient_id')['score'].sum()
            subscale_scores[subscale_name] = scores

        return subscale_scores

    def identify_significant_trauma(
        self, 
        subscale_scores: Dict[str, pd.Series], 
        threshold: int = None
    ) -> pd.DataFrame:
        """
        Identify participants with clinically significant CTQ subscales.

        Args:
            subscale_scores: Dictionary of subscale scores from calculate_subscale_scores()
            threshold: Clinical cutoff (default: 13, ≥13 is significant)

        Returns:
            DataFrame with columns:
            - recipient_id (index)
            - [subscale]_score for each subscale
            - [subscale]_significant (bool) for each subscale
            - has_any_significant (bool)
            - n_significant_subscales (int)
            - total_ctq_score (int)
        """
        if not subscale_scores:
            return pd.DataFrame()

        if threshold is None:
            threshold = self.cutoff

        # Combine all subscale scores into one DataFrame
        df_list = []
        for subscale_name, scores in subscale_scores.items():
            df = pd.DataFrame({
                'recipient_id': scores.index,
                f'{subscale_name}_score': scores.values,
                f'{subscale_name}_significant': scores.values >= threshold
            })
            df_list.append(df)

        # Merge all subscales
        result = df_list[0]
        for df in df_list[1:]:
            result = result.merge(df, on='recipient_id', how='outer')

        result = result.set_index('recipient_id')

        # Add summary columns
        significant_cols = [col for col in result.columns if col.endswith('_significant')]
        result['has_any_significant'] = result[significant_cols].any(axis=1)
        result['n_significant_subscales'] = result[significant_cols].sum(axis=1)

        # Calculate total CTQ score (sum of all 5 subscales)
        score_cols = [col for col in result.columns if col.endswith('_score')]
        result['total_ctq_score'] = result[score_cols].sum(axis=1)

        return result

    def get_trauma_profile(self, participant_id: str, subscale_scores: Dict[str, pd.Series]) -> Dict:
        """
        Get comprehensive CTQ profile for a single participant.

        Args:
            participant_id: Participant ID
            subscale_scores: Dictionary of subscale scores

        Returns:
            Dictionary with complete CTQ profile
        """
        profile = {
            'recipient_id': participant_id,
            'subscale_scores': {},
            'significant_subscales': [],
            'has_any_significant': False,
            'total_ctq_score': 0,
            'severity': 'None'
        }

        total = 0
        for subscale_name, scores in subscale_scores.items():
            if participant_id in scores.index:
                score = scores.loc[participant_id]
                profile['subscale_scores'][subscale_name] = score
                total += score

                if score >= self.cutoff:
                    profile['significant_subscales'].append(subscale_name)
                    profile['has_any_significant'] = True

        profile['total_ctq_score'] = total
        profile['severity'] = self._get_severity_category(total)

        return profile

    def _get_severity_category(self, total_score: float) -> str:
        """
        Categorize overall CTQ severity based on total score.

        Args:
            total_score: Sum of all 5 subscales (range: 5-125, with 28 items actually)

        Returns:
            Severity category string
        """
        if pd.isna(total_score):
            return 'Unknown'
        
        # Based on total score ranges
        if total_score < 40:
            return 'None'
        elif total_score < 60:
            return 'Low'
        elif total_score < 80:
            return 'Moderate'
        else:
            return 'Severe'

    def get_summary_statistics(self, subscale_scores: Dict[str, pd.Series]) -> Dict:
        """
        Get summary statistics across all participants.

        Args:
            subscale_scores: Dictionary of subscale scores

        Returns:
            Dictionary with summary statistics
        """
        stats = {
            'n_participants': 0,
            'subscale_means': {},
            'subscale_prevalence': {},  # % above cutoff
            'overall_prevalence': 0.0  # % with any subscale above cutoff
        }

        if not subscale_scores:
            return stats

        # Get n_participants from first non-empty subscale
        for scores in subscale_scores.values():
            if len(scores) > 0:
                stats['n_participants'] = len(scores)
                break

        # Calculate means and prevalence per subscale
        for subscale_name, scores in subscale_scores.items():
            if len(scores) > 0:
                stats['subscale_means'][subscale_name] = scores.mean()
                stats['subscale_prevalence'][subscale_name] = (
                    (scores >= self.cutoff).sum() / len(scores)
                )

        # Overall prevalence (any subscale above cutoff)
        significant_df = self.identify_significant_trauma(subscale_scores)
        if len(significant_df) > 0:
            stats['overall_prevalence'] = significant_df['has_any_significant'].mean()

        return stats
