"""
Unified Trauma Analyzer
========================

A comprehensive trauma analysis tool for research combining RAPS, LEC, and CTQ data.

Main Components:
- Trauma categorization (19 categories)
- Childhood trauma detection (narrative + CTQ)
- Temporal analysis (time-since-trauma)
- Cross-instrument agreement analysis
- DSM-5 Criterion A assessment

Usage:
    >>> from unified_trauma_analyzer import UnifiedTraumaAnalyzer
    >>> analyzer = UnifiedTraumaAnalyzer()
    >>> analyzer.load_data()
    >>> results = analyzer.analyze()
"""

__version__ = '1.0.0'
__author__ = 'Research Team'

# Main API
from unified_trauma_analyzer.core import UnifiedTraumaAnalyzer

# Expose key classes for advanced usage
from unified_trauma_analyzer.data.loader import DataLoader
from unified_trauma_analyzer.categorization.trauma_categorizer import TraumaCategorizer
from unified_trauma_analyzer.childhood.ctq_analyzer import CTQAnalyzer
from unified_trauma_analyzer.childhood.narrative_detector import NarrativeChildhoodDetector
from unified_trauma_analyzer.temporal.extractor import TemporalExtractor

__all__ = [
    'UnifiedTraumaAnalyzer',
    'DataLoader',
    'TraumaCategorizer',
    'CTQAnalyzer',
    'NarrativeChildhoodDetector',
    'TemporalExtractor',
]
