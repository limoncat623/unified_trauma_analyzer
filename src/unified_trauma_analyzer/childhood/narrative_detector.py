"""Narrative Childhood Trauma Detection - Detect childhood trauma from text."""

import pandas as pd
import re
from typing import Dict, Optional
from unified_trauma_analyzer.childhood.config import (
    CHILDHOOD_INDICATORS, AGE_PATTERNS, FAMILY_CONTEXT, CHILDHOOD_CATEGORY
)


class NarrativeChildhoodDetector:
    """Detect childhood trauma from narrative text descriptions."""

    def __init__(self):
        self.indicators = CHILDHOOD_INDICATORS
        self.age_patterns = AGE_PATTERNS
        self.family_context = FAMILY_CONTEXT
        self.childhood_category = CHILDHOOD_CATEGORY

    def detect(self, text: str, trauma_category: str = None) -> Dict:
        """
        Detect if trauma description indicates childhood trauma.

        Args:
            text: Trauma description text
            trauma_category: Optional trauma category (from categorization module)

        Returns:
            Dictionary with detection results
        """
        if pd.isna(text) or not text.strip():
            return {
                'is_childhood_trauma': False,
                'confidence': 0.0,
                'developmental_stage': None,
                'estimated_age': None,
                'detection_method': 'no_text',
                'indicators_found': []
            }

        text_lower = text.lower()

        # Try age extraction first (most reliable)
        age_result = self._extract_age(text_lower)
        if age_result['found']:
            return age_result

        # Check for life stage keywords
        stage_result = self._detect_life_stage(text_lower)
        if stage_result['found']:
            return stage_result

        # Check for family/parental context
        family_result = self._detect_family_context(text_lower)
        if family_result['found']:
            return family_result

        # Check if trauma category is childhood-specific
        if trauma_category == self.childhood_category:
            return {
                'is_childhood_trauma': True,
                'confidence': 0.7,
                'developmental_stage': 'childhood_unspecified',
                'estimated_age': None,
                'detection_method': 'category',
                'indicators_found': [trauma_category]
            }

        # No childhood indicators found
        return {
            'is_childhood_trauma': False,
            'confidence': 0.0,
            'developmental_stage': None,
            'estimated_age': None,
            'detection_method': 'none',
            'indicators_found': []
        }

    def _extract_age(self, text: str) -> Dict:
        """Extract explicit age mentions from text."""
        for pattern in self.age_patterns:
            match = re.search(pattern, text)
            if match:
                try:
                    age = int(match.group(1))
                    if age < 18:  # Childhood cutoff
                        stage = self._age_to_stage(age)
                        return {
                            'found': True,
                            'is_childhood_trauma': True,
                            'confidence': 0.95,
                            'developmental_stage': stage,
                            'estimated_age': age,
                            'detection_method': 'explicit_age',
                            'indicators_found': [match.group(0)]
                        }
                except (ValueError, IndexError):
                    continue

        return {'found': False}

    def _detect_life_stage(self, text: str) -> Dict:
        """Detect life stage keywords."""
        indicators_found = []

        for stage, keywords in self.indicators.items():
            for keyword in keywords:
                if keyword in text:
                    indicators_found.append(keyword)

                    # Estimate age from stage
                    est_age = self._stage_to_age(stage)

                    return {
                        'found': True,
                        'is_childhood_trauma': True,
                        'confidence': 0.8,
                        'developmental_stage': stage,
                        'estimated_age': est_age,
                        'detection_method': 'life_stage_keyword',
                        'indicators_found': indicators_found
                    }

        return {'found': False}

    def _detect_family_context(self, text: str) -> Dict:
        """Detect family/parental context suggesting childhood."""
        indicators_found = []

        for context_word in self.family_context:
            if context_word in text:
                indicators_found.append(context_word)

        if indicators_found:
            return {
                'found': True,
                'is_childhood_trauma': True,
                'confidence': 0.6,
                'developmental_stage': 'childhood_unspecified',
                'estimated_age': None,
                'detection_method': 'family_context',
                'indicators_found': indicators_found
            }

        return {'found': False}

    def _age_to_stage(self, age: int) -> str:
        """Convert age to developmental stage."""
        if age <= 2:
            return 'infancy'
        elif age <= 5:
            return 'early_childhood'
        elif age <= 11:
            return 'middle_childhood'
        elif age <= 17:
            return 'adolescence'
        else:
            return 'adult'

    def _stage_to_age(self, stage: str) -> Optional[int]:
        """Estimate typical age from developmental stage."""
        stage_ages = {
            'infancy': 1,
            'early_childhood': 4,
            'middle_childhood': 8,
            'adolescence': 14
        }
        return stage_ages.get(stage)
