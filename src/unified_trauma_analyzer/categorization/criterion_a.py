"""
Criterion A Assessment Module

Assesses whether trauma descriptions meet DSM-5 PTSD Criterion A:
Exposure to actual or threatened death, serious injury, or sexual violence.
"""
import pandas as pd

class CriterionAAssessor:
    """Assess DSM-5 Criterion A compliance for trauma descriptions."""

    def __init__(self):
        # DSM-5 Criterion A: actual or threatened death, serious injury, or sexual violence
        self.criterion_a_indicators = {
            'death': [
                'death', 'died', 'killed', 'murdered', 'suicide', 'overdose',
                'dead', 'dying', 'fatal', 'fatality', 'deceased'
            ],
            'threatened_death': [
                'tried to kill', 'trying to kill', 'threatened to kill', 'kill me',
                'thought i was going to die', 'thought i would die', 'going to die',
                'nearly died', 'almost died', 'could have died'
            ],
            'serious_injury': [
                'injured', 'injury', 'severe injury', 'serious injury', 'badly hurt',
                'broken bones', 'fracture', 'head injury', 'brain injury', 'paralyzed',
                'hospitalized', 'emergency room', 'ambulance', 'surgery', 'icu',
                'life threatening', 'critical condition', 'trauma', 'severe pain'
            ],
            'sexual_violence': [
                'sexual assault', 'rape', 'raped', 'sexual abuse', 'molested',
                'sexual violence', 'sexually assaulted', 'sexually abused',
                'inappropriate touching', 'fondled', 'molestation', 'penetrat',
                'forced sex', 'forced me', 'sexually exploited'
            ],
            'physical_violence': [
                'beaten', 'beat me', 'hit me', 'attacked', 'assault', 'assaulted',
                'choke', 'choked', 'strangle', 'stabbed', 'shot', 'shooting',
                'punched', 'kicked', 'violent', 'violence', 'abused'
            ],
            'accident': [
                'car accident', 'car crash', 'accident', 'collision', 'wreck',
                'crash', 'hit by', 'run over'
            ],
            'disaster': [
                'hurricane', 'tornado', 'earthquake', 'flood', 'house fire', 'building fire',
                'caught fire', 'on fire', 'fire destroyed', 'explosion', 'disaster', 'catastrophe'
            ],
            'combat': [
                'combat', 'war', 'battlefield', 'deployed', 'military action',
                'under fire', 'explosion', 'ied'
            ]
        }

    def assess(self, text: str) -> dict:
        """
        Assess if text meets DSM-5 Criterion A.

        Args:
            text: Trauma description text

        Returns:
            dict with keys:
                - meets_criterion_a: bool
                - confidence: float (0.0-1.0)
                - criterion_a_type: str (category that matched)
                - keywords_found: list of matched keywords
        """
        if pd.isna(text) or not text.strip():
            return {
                'meets_criterion_a': False,
                'confidence': 0.0,
                'criterion_a_type': 'none',
                'keywords_found': []
            }

        text_lower = text.lower()

        # Check each category
        matched_categories = []
        all_keywords_found = []

        for category, keywords in self.criterion_a_indicators.items():
            matched_keywords = [kw for kw in keywords if kw in text_lower]
            if matched_keywords:
                matched_categories.append(category)
                all_keywords_found.extend(matched_keywords)

        if matched_categories:
            # Criterion A is met
            primary_type = matched_categories[0]  # Use first match as primary

            # Higher confidence if multiple categories match
            confidence = 0.8 if len(matched_categories) == 1 else 0.9

            return {
                'meets_criterion_a': True,
                'confidence': confidence,
                'criterion_a_type': primary_type,
                'keywords_found': all_keywords_found[:5]  # Limit to 5 for brevity
            }
        else:
            # No clear Criterion A indicators found
            # This doesn't definitively mean it doesn't meet Criterion A,
            # just that our keyword matching didn't find clear indicators
            return {
                'meets_criterion_a': False,
                'confidence': 0.5,  # Low confidence in the negative
                'criterion_a_type': 'unclear',
                'keywords_found': []
            }
