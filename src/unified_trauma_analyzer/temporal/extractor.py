"""Temporal Information Extraction - Extract time-since-trauma from text."""

import re
import pandas as pd
from typing import Dict, Optional, List
from datetime import datetime


class TemporalExtractor:
    """Extract temporal information from trauma narratives."""

    def __init__(self):
        """Initialize temporal patterns."""
        # Patterns for explicit time expressions
        self.patterns = {
            'years_ago': [
                r'(\d+)\s*years?\s*ago',
                r'(\d+)\s*yrs?\s*ago',
            ],
            'months_ago': [
                r'(\d+)\s*months?\s*ago',
                r'(\d+)\s*mos?\s*ago',
            ],
            'at_age': [
                r'when\s+i\s+was\s+(\d+)',
                r'at\s+age\s+(\d+)',
                r'i\s+was\s+(\d+)\s+years?\s+old',
                r'age\s+(\d+)',
            ],
            'in_year': [
                r'in\s+(19\d{2}|20\d{2})',
                r'year\s+(19\d{2}|20\d{2})',
            ],
            'relative_time': [
                r'last\s+(year|month|week)',
                r'this\s+(year|month|week)',
                r'a\s+few\s+(years?|months?)\s+ago',
                r'several\s+(years?|months?)\s+ago',
                r'many\s+years?\s+ago',
                r'recently',
                r'just\s+happened',
            ],
            'life_stage': [
                r'(childhood|adolescence|teen|teenager|young\s+adult)',
                r'as\s+a\s+(child|teen|teenager|kid)',
                r'when\s+i\s+was\s+(young|a\s+child|a\s+teen)',
                r'in\s+(elementary|middle|high)\s+school',
                r'in\s+college',
            ]
        }

    def extract(self, text: str, current_age: Optional[int] = None, le20_response: str = None) -> Dict:
        """
        Extract temporal information from trauma description.

        Args:
            text: Trauma description text
            current_age: Current age of participant (if available)
            le20_response: LEC question 20 response about time (optional)

        Returns:
            Dictionary with temporal information
        """
        if pd.isna(text) or not text.strip():
            return {
                'time_since_trauma_years': None,
                'age_at_trauma': None,
                'temporal_method': 'no_text',
                'temporal_confidence': 0.0,
                'temporal_expression': None
            }

        # PRIORITY: Try extracting from LEC le20 response first (most reliable)
        if le20_response and not pd.isna(le20_response):
            le20_lower = str(le20_response).lower()

            # Try years ago pattern
            result = self._extract_years_ago(le20_lower)
            if result['found']:
                result['temporal_method'] = 'lec_le20'
                result['temporal_confidence'] = 0.9  # Higher confidence from structured survey
                return result

            # Try months ago pattern
            result = self._extract_months_ago(le20_lower)
            if result['found']:
                result['temporal_method'] = 'lec_le20'
                result['temporal_confidence'] = 0.9
                return result

            # Try year pattern
            result = self._extract_from_year(le20_lower)
            if result['found']:
                result['temporal_method'] = 'lec_le20'
                result['temporal_confidence'] = 0.9
                return result

        text_lower = text.lower()

        # Try to extract years ago (highest confidence)
        result = self._extract_years_ago(text_lower)
        if result['found']:
            return result

        # Try to extract months ago
        result = self._extract_months_ago(text_lower)
        if result['found']:
            return result

        # Try to extract age at trauma (requires current age)
        if current_age:
            result = self._extract_age_at_trauma(text_lower, current_age)
            if result['found']:
                return result

        # Try to extract from year mention
        result = self._extract_from_year(text_lower)
        if result['found']:
            return result

        # Try relative time expressions
        result = self._extract_relative_time(text_lower)
        if result['found']:
            return result

        # Try life stage extraction
        result = self._extract_life_stage(text_lower, current_age)
        if result['found']:
            return result

        # No temporal information found
        return {
            'time_since_trauma_years': None,
            'age_at_trauma': None,
            'temporal_method': 'none',
            'temporal_confidence': 0.0,
            'temporal_expression': None
        }

    def _extract_years_ago(self, text: str) -> Dict:
        """Extract 'X years ago' patterns."""
        for pattern in self.patterns['years_ago']:
            match = re.search(pattern, text)
            if match:
                years = int(match.group(1))
                return {
                    'found': True,
                    'time_since_trauma_years': years,
                    'age_at_trauma': None,
                    'temporal_method': 'years_ago',
                    'temporal_confidence': 0.9,
                    'temporal_expression': match.group(0)
                }
        return {'found': False}

    def _extract_months_ago(self, text: str) -> Dict:
        """Extract 'X months ago' patterns."""
        for pattern in self.patterns['months_ago']:
            match = re.search(pattern, text)
            if match:
                months = int(match.group(1))
                years = months / 12.0
                return {
                    'found': True,
                    'time_since_trauma_years': round(years, 2),
                    'age_at_trauma': None,
                    'temporal_method': 'months_ago',
                    'temporal_confidence': 0.9,
                    'temporal_expression': match.group(0)
                }
        return {'found': False}

    def _extract_age_at_trauma(self, text: str, current_age: int) -> Dict:
        """Extract age at trauma and calculate time since."""
        for pattern in self.patterns['at_age']:
            match = re.search(pattern, text)
            if match:
                try:
                    age_at_trauma = int(match.group(1))
                    if age_at_trauma < current_age:
                        years_since = current_age - age_at_trauma
                        return {
                            'found': True,
                            'time_since_trauma_years': years_since,
                            'age_at_trauma': age_at_trauma,
                            'temporal_method': 'age_at_trauma',
                            'temporal_confidence': 0.85,
                            'temporal_expression': match.group(0)
                        }
                except (ValueError, IndexError):
                    continue
        return {'found': False}

    def _extract_from_year(self, text: str) -> Dict:
        """Extract from year mention."""
        current_year = datetime.now().year

        for pattern in self.patterns['in_year']:
            match = re.search(pattern, text)
            if match:
                try:
                    year = int(match.group(1))
                    if year <= current_year:
                        years_since = current_year - year
                        return {
                            'found': True,
                            'time_since_trauma_years': years_since,
                            'age_at_trauma': None,
                            'temporal_method': 'year_mention',
                            'temporal_confidence': 0.8,
                            'temporal_expression': match.group(0)
                        }
                except (ValueError, IndexError):
                    continue
        return {'found': False}

    def _extract_relative_time(self, text: str) -> Dict:
        """Extract relative time expressions."""
        # Mapping of expressions to approximate years
        relative_times = {
            'recently': 0.5,
            'just happened': 0.1,
            'last year': 1.0,
            'last month': 0.08,
            'last week': 0.02,
            'this year': 0.5,
            'this month': 0.04,
            'a few years ago': 3.0,
            'a few months ago': 0.25,
            'several years ago': 5.0,
            'several months ago': 0.5,
            'many years ago': 10.0,
        }

        for pattern in self.patterns['relative_time']:
            match = re.search(pattern, text)
            if match:
                expression = match.group(0)
                # Find matching time estimate
                for key, years in relative_times.items():
                    if key in expression:
                        return {
                            'found': True,
                            'time_since_trauma_years': years,
                            'age_at_trauma': None,
                            'temporal_method': 'relative_time',
                            'temporal_confidence': 0.5,
                            'temporal_expression': expression
                        }
        return {'found': False}

    def _extract_life_stage(self, text: str, current_age: Optional[int]) -> Dict:
        """Extract from life stage mentions."""
        # Mapping of life stages to typical ages
        life_stage_ages = {
            'childhood': 8,
            'child': 8,
            'kid': 8,
            'young': 8,
            'elementary': 8,
            'middle school': 12,
            'teen': 15,
            'teenager': 15,
            'adolescence': 15,
            'high school': 16,
            'young adult': 20,
            'college': 20,
        }

        for pattern in self.patterns['life_stage']:
            match = re.search(pattern, text)
            if match:
                stage = match.group(1) if len(match.groups()) > 0 else match.group(0)
                # Find matching age estimate
                for key, typical_age in life_stage_ages.items():
                    if key in stage:
                        age_at_trauma = typical_age
                        time_since = None
                        if current_age:
                            time_since = current_age - age_at_trauma

                        return {
                            'found': True,
                            'time_since_trauma_years': time_since,
                            'age_at_trauma': age_at_trauma,
                            'temporal_method': 'life_stage',
                            'temporal_confidence': 0.6,
                            'temporal_expression': match.group(0)
                        }
        return {'found': False}

    def extract_batch(self, data: pd.DataFrame, text_column: str = 'raps_response',
                     age_column: Optional[str] = None) -> pd.DataFrame:
        """
        Extract temporal information for multiple participants.

        Args:
            data: DataFrame with trauma descriptions
            text_column: Column name with text
            age_column: Column name with current age (optional)

        Returns:
            DataFrame with temporal information columns
        """
        results = []

        for _, row in data.iterrows():
            text = row[text_column]
            current_age = row[age_column] if age_column and age_column in row else None

            temporal_info = self.extract(text, current_age)
            results.append(temporal_info)

        temporal_df = pd.DataFrame(results)

        # Add to original data
        result_df = data.copy()
        for col in temporal_df.columns:
            result_df[col] = temporal_df[col]

        return result_df
