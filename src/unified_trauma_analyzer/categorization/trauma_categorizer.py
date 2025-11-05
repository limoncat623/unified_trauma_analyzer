"""Trauma Categorizer - Categorizes trauma into 19 categories."""
import pandas as pd
from unified_trauma_analyzer.categorization.config import TRAUMA_CATEGORIES, NONSENSE_PATTERNS

class TraumaCategorizer:
    def __init__(self):
        self.trauma_categories = TRAUMA_CATEGORIES
    
    def categorize(self, text: str) -> dict:
        if pd.isna(text) or not text.strip():
            return {'detailed_category': 'No Response', 'broad_category': 'missing', 'confidence': 0.0, 'keywords_matched': []}

        text_lower = text.lower()

        # Find ALL matches with their best (longest) keyword
        matches = []
        for category, keywords in self.trauma_categories.items():
            if category == 'Other/Unspecified':
                continue

            # Find all matching keywords for this category
            matched_keywords = [kw for kw in keywords if kw in text_lower]

            if matched_keywords:
                # Use the longest/most specific keyword as the score
                best_keyword = max(matched_keywords, key=len)
                matches.append({
                    'category': category,
                    'keyword': best_keyword,
                    'score': len(best_keyword)  # Longer keywords are more specific
                })

        # If we have matches, return the best one (highest score)
        if matches:
            best_match = max(matches, key=lambda x: x['score'])
            return {
                'detailed_category': best_match['category'],
                'broad_category': 'trauma',
                'confidence': 0.8,
                'keywords_matched': [best_match['keyword']]
            }

        # No matches found
        return {'detailed_category': 'Other/Unspecified', 'broad_category': 'other', 'confidence': 0.2, 'keywords_matched': []}
