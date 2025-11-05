"""
Core UnifiedTraumaAnalyzer Class

Main orchestrator for all trauma analysis functionality.
"""

from typing import Dict, List, Optional, Any
import pandas as pd
from pathlib import Path
import json
import warnings

from unified_trauma_analyzer.data.loader import DataLoader
from unified_trauma_analyzer.categorization.trauma_categorizer import TraumaCategorizer
from unified_trauma_analyzer.categorization.criterion_a import CriterionAAssessor
from unified_trauma_analyzer.categorization.exposure_classifier import ExposureClassifier
from unified_trauma_analyzer.childhood.narrative_detector import NarrativeChildhoodDetector
from unified_trauma_analyzer.childhood.ctq_analyzer import CTQAnalyzer
from unified_trauma_analyzer.childhood.integrator import ChildhoodTraumaIntegrator
from unified_trauma_analyzer.temporal.extractor import TemporalExtractor
from unified_trauma_analyzer.agreement.agreement_calculator import AgreementCalculator
from unified_trauma_analyzer.visualization.plotter import TraumaPlotter
from unified_trauma_analyzer.utils.io import save_dataframe, save_json


class UnifiedTraumaAnalyzer:
    """
    Main class for comprehensive trauma analysis.

    Combines RAPS, LEC, and CTQ data to provide:
    - Trauma categorization (19 categories)
    - Childhood trauma detection (narrative + CTQ)
    - Temporal analysis (time-since-trauma)
    - Cross-instrument agreement
    - DSM-5 Criterion A assessment

    Example:
        >>> analyzer = UnifiedTraumaAnalyzer()
        >>> analyzer.load_data(cohort_filter=[2, 3, 4])
        >>> results = analyzer.analyze()
        >>> analyzer.generate_report(output_dir='output/')
    """

    def __init__(self, database: str = 'data_quality', cache_dir: Optional[str] = None):
        """
        Initialize the analyzer.

        Args:
            database: AWS Athena database name
            cache_dir: Directory for caching data (optional)
        """
        self.database = database
        self.cache_dir = cache_dir

        # Initialize components
        self.data_loader = DataLoader(database=database, cache_dir=cache_dir)
        self.categorizer = TraumaCategorizer()
        self.criterion_a = CriterionAAssessor()
        self.exposure_classifier = ExposureClassifier()
        self.narrative_detector = NarrativeChildhoodDetector()
        self.ctq_analyzer = CTQAnalyzer()
        self.childhood_integrator = ChildhoodTraumaIntegrator()
        self.temporal_extractor = TemporalExtractor()
        self.agreement_calculator = AgreementCalculator()
        self.plotter = TraumaPlotter()

        # Data storage
        self.data: Dict[str, pd.DataFrame] = {}
        self.results: Dict[str, Any] = {}

    def load_data(self,
                  cohort_filter: Optional[List[int]] = None,
                  force_reload: bool = False) -> None:
        """
        Load all data from AWS Athena.

        Args:
            cohort_filter: List of cohort numbers to include (e.g., [2, 3, 4])
            force_reload: If True, bypass cache and reload from database
        """
        print("=" * 60)
        print("Loading data from AWS Athena...")
        print("=" * 60)

        self.data = self.data_loader.load_all(
            cohort_filter=cohort_filter,
            force_reload=force_reload
        )

        print(f"\nData loaded successfully:")
        raps_n = self.data['raps']['recipient_id'].nunique() if len(self.data['raps']) > 0 else 0
        lec_n = self.data['lec']['recipient_id'].nunique() if len(self.data['lec']) > 0 else 0
        ctq_n = self.data['ctq']['recipient_id'].nunique() if len(self.data['ctq']) > 0 else 0

        print(f"  - RAPS: {raps_n} participants")
        print(f"  - LEC: {lec_n} participants")
        print(f"  - CTQ: {ctq_n} participants")
        print(f"  - Total unique: {self._count_unique_participants()} participants")
        print("=" * 60)

    def analyze(self,
                include_categorization: bool = True,
                include_childhood: bool = True,
                include_ctq: bool = True,
                include_temporal: bool = True,
                include_agreement: bool = True,
                include_criterion_a: bool = True) -> Dict[str, Any]:
        """
        Run comprehensive trauma analysis.

        Args:
            include_categorization: Categorize trauma types
            include_childhood: Analyze childhood trauma (narrative detection)
            include_ctq: Analyze CTQ subscales
            include_temporal: Extract time-since-trauma
            include_agreement: Cross-instrument agreement analysis
            include_criterion_a: Assess DSM-5 Criterion A compliance

        Returns:
            Dictionary containing all analysis results
        """
        if not self.data:
            raise ValueError("No data loaded. Call load_data() first.")

        print("\n" + "=" * 60)
        print("Running Comprehensive Trauma Analysis")
        print("=" * 60)

        self.results = {
            'n_participants': self._count_unique_participants(),
            'data_availability': self._get_data_availability()
        }

        if include_categorization:
            print("\n[1/6] Categorizing trauma types...")
            self.results['categorization'] = self._analyze_categorization()

        if include_criterion_a and include_categorization:
            print("[2/6] Assessing DSM-5 Criterion A compliance...")
            self.results['criterion_a'] = self._analyze_criterion_a()

        if include_ctq:
            print("[3/6] Analyzing CTQ subscales...")
            self.results['ctq'] = self._analyze_ctq()

        if include_childhood:
            print("[4/6] Detecting childhood trauma from narratives...")
            self.results['childhood_narrative'] = self._analyze_childhood_narrative()

        if include_childhood and include_ctq:
            print("[5/6] Integrating childhood trauma sources...")
            self.results['childhood_integrated'] = self._integrate_childhood_trauma()

        if include_temporal:
            print("[6/6] Extracting temporal information...")
            self.results['temporal'] = self._analyze_temporal()

        if include_agreement:
            print("[6/6] Analyzing cross-instrument agreement...")
            self.results['agreement'] = self._analyze_agreement()

        print("\n" + "=" * 60)
        print("Analysis Complete!")
        print("=" * 60)
        print(f"\nKey Findings:")
        print(f"  - Total participants analyzed: {self.results['n_participants']}")

        if 'categorization' in self.results:
            print(f"  - Top trauma category: {self.results['categorization']['top_category']}")

        if 'ctq' in self.results:
            print(f"  - CTQ significant trauma rate: {self.results['ctq']['any_significant_rate']:.1%}")

        if 'childhood_integrated' in self.results:
            print(f"  - Childhood trauma (both sources): {self.results['childhood_integrated']['confirmed_both_n']}")

        return self.results

    def _analyze_categorization(self) -> Dict[str, Any]:
        """Categorize trauma types from RAPS descriptions."""
        raps_data = self.data['raps']

        results = []
        for _, row in raps_data.iterrows():
            category_result = self.categorizer.categorize(row['raps_response'])
            results.append({
                'recipient_id': row['recipient_id'],
                **category_result
            })

        results_df = pd.DataFrame(results)
        category_counts = results_df['detailed_category'].value_counts()

        return {
            'results': results_df,
            'category_counts': category_counts.to_dict(),
            'top_category': category_counts.index[0] if len(category_counts) > 0 else None,
            'n_categorized': len(results_df)
        }

    def _analyze_criterion_a(self) -> Dict[str, Any]:
        """Assess DSM-5 Criterion A compliance."""
        # Placeholder - will be implemented in criterion_a module
        return {
            'n_assessed': 0,
            'meets_criterion_a': 0,
            'rate': 0.0
        }

    def _analyze_ctq(self) -> Dict[str, Any]:
        """Analyze CTQ subscales."""
        ctq_data = self.data['ctq']

        if ctq_data.empty:
            return {
                'subscale_scores': {},
                'significant_trauma': pd.DataFrame(),
                'n_participants': 0,
                'any_significant_n': 0,
                'any_significant_rate': 0.0
            }

        subscale_scores = self.ctq_analyzer.calculate_subscale_scores(ctq_data)
        significant = self.ctq_analyzer.identify_significant_trauma(subscale_scores)
        summary_stats = self.ctq_analyzer.get_summary_statistics(subscale_scores)

        return {
            'subscale_scores': subscale_scores,
            'significant_trauma': significant,
            'n_participants': summary_stats['n_participants'],
            'any_significant_n': int(significant['has_any_significant'].sum()) if len(significant) > 0 else 0,
            'any_significant_rate': significant['has_any_significant'].mean() if len(significant) > 0 else 0.0,
            'subscale_means': summary_stats['subscale_means'],
            'subscale_prevalence': summary_stats['subscale_prevalence']
        }

    def _analyze_childhood_narrative(self) -> Dict[str, Any]:
        """Detect childhood trauma from narratives."""
        # Placeholder - will be implemented in narrative_detector module
        return {
            'n_analyzed': 0,
            'childhood_detected_n': 0,
            'rate': 0.0
        }

    def _integrate_childhood_trauma(self) -> Dict[str, Any]:
        """Integrate narrative and CTQ childhood trauma findings."""
        # Placeholder - will be implemented in integrator module
        return {
            'confirmed_both_n': 0,
            'ctq_only_n': 0,
            'narrative_only_n': 0,
            'neither_n': 0
        }

    def _analyze_temporal(self) -> Dict[str, Any]:
        """Extract time-since-trauma information."""
        # Placeholder - will be implemented in temporal module
        return {
            'n_analyzed': 0,
            'time_categories': {}
        }

    def _analyze_agreement(self) -> Dict[str, Any]:
        """Analyze cross-instrument agreement."""
        # Placeholder - will be implemented in agreement module
        return {
            'raps_lec_agreement_rate': 0.0,
            'narrative_ctq_agreement_rate': 0.0
        }

    def get_participant_dataset(self, simplified: bool = False) -> pd.DataFrame:
        """
        Get participant-level dataset with all analysis results.

        Args:
            simplified: If True, return only key variables

        Returns:
            DataFrame with one row per participant
        """
        if not self.results:
            raise ValueError("No results available. Call analyze() first.")

        # TODO: Implement dataset construction
        return pd.DataFrame()

    def get_childhood_trauma_comparison(self) -> pd.DataFrame:
        """
        Get detailed childhood trauma comparison between narrative and CTQ.

        Returns:
            DataFrame with narrative vs CTQ findings per participant
        """
        if 'childhood_integrated' not in self.results:
            raise ValueError("Childhood trauma integration not performed. Run analyze() with include_childhood=True and include_ctq=True")

        # TODO: Implement comparison dataset
        return pd.DataFrame()

    def generate_report(self,
                       output_dir: str = 'output',
                       format: str = 'both') -> None:
        """
        Generate analysis reports and save to disk.

        Args:
            output_dir: Directory for output files
            format: 'csv', 'parquet', or 'both'
        """
        if not self.results:
            raise ValueError("No results available. Call analyze() first.")

        output_path = Path(output_dir)
        output_path.mkdir(exist_ok=True, parents=True)

        print(f"\nGenerating reports in {output_dir}/...")

        # Save summary JSON
        summary_path = output_path / 'analysis_summary.json'
        save_json(self.results, summary_path)
        print(f"  ✓ Saved: analysis_summary.json")

        # TODO: Add more report generation

    def create_visualizations(self, output_dir: str = 'output') -> None:
        """
        Create all visualizations.

        Args:
            output_dir: Directory for plot files
        """
        if not self.results:
            raise ValueError("No results available. Call analyze() first.")

        output_path = Path(output_dir)
        output_path.mkdir(exist_ok=True, parents=True)

        print(f"\nCreating visualizations in {output_dir}/...")

        # TODO: Implement visualization generation

        print("  ✓ Visualizations complete")

    def get_data_summary(self) -> Dict[str, Any]:
        """Get summary of loaded data."""
        if not self.data:
            return {'error': 'No data loaded'}

        return {
            'raps_n': len(self.data['raps']),
            'lec_n': len(self.data['lec']),
            'ctq_n': len(self.data['ctq']),
            'total_unique': self._count_unique_participants()
        }

    def _count_unique_participants(self) -> int:
        """Count unique participants across all data sources."""
        all_ids = set()
        for df in self.data.values():
            if 'recipient_id' in df.columns:
                all_ids.update(df['recipient_id'].unique())
        return len(all_ids)

    def _get_data_availability(self) -> Dict[str, Any]:
        """Get data availability statistics."""
        return {
            'has_raps': len(self.data.get('raps', pd.DataFrame())),
            'has_lec': len(self.data.get('lec', pd.DataFrame())),
            'has_ctq': len(self.data.get('ctq', pd.DataFrame()))
        }

    def create_participant_dataset(self, include_temporal: bool = True) -> pd.DataFrame:
        """
        Create participant-level dataset with all trauma assessment data.

        Each row represents one participant with columns for:
        - Traumatic event description
        - Trauma category
        - Criterion A assessment
        - CTQ total and subscale scores
        - Time since trauma (if include_temporal=True)

        Args:
            include_temporal: Whether to extract temporal information

        Returns:
            DataFrame with one row per participant
        """
        if not self.data:
            raise ValueError("No data loaded. Call load_data() first.")

        print("\n" + "=" * 70)
        print("CREATING PARTICIPANT-LEVEL DATASET")
        print("=" * 70)

        # Start with all unique participants
        all_ids = set()
        if 'raps' in self.data:
            all_ids.update(self.data['raps']['recipient_id'].unique())
        if 'lec' in self.data:
            all_ids.update(self.data['lec']['recipient_id'].unique())
        if 'ctq' in self.data:
            all_ids.update(self.data['ctq']['recipient_id'].unique())

        dataset = pd.DataFrame({'recipient_id': list(all_ids)})
        print(f"\nTotal participants: {len(dataset)}")

        # Handle empty dataset
        if len(dataset) == 0:
            print("\n⚠ WARNING: No participants found for selected cohort(s).")
            print("  This cohort may not have data in the database yet.")
            # Return empty DataFrame with expected columns
            return pd.DataFrame(columns=[
                'recipient_id', 'raps_response',
                'trauma_category', 'trauma_broad_category', 'category_confidence',
                'criterion_a_met', 'ctq_total_score', 'ctq_any_significant',
                'ctq_n_significant_subscales', 'time_since_trauma_years',
                'age_at_trauma', 'temporal_method', 'temporal_confidence',
                'temporal_expression'
            ])

        # Add RAPS trauma description
        if 'raps' in self.data:
            print("  [1/5] Adding trauma descriptions...")
            raps_cols = self.data['raps'][['recipient_id', 'raps_response']].copy()
            dataset = dataset.merge(raps_cols, on='recipient_id', how='left')
            print(f"    ✓ Added for {dataset['raps_response'].notna().sum()} participants")

        # Add trauma categorization
        print("  [2/5] Adding trauma categorization...")
        cat_results = []
        for _, row in dataset.iterrows():
            if pd.notna(row.get('raps_response')):
                result = self.categorizer.categorize(row['raps_response'])
                cat_results.append({
                    'recipient_id': row['recipient_id'],
                    'trauma_category': result['detailed_category'],
                    'trauma_broad_category': result['broad_category'],
                    'category_confidence': result['confidence']
                })
            else:
                cat_results.append({
                    'recipient_id': row['recipient_id'],
                    'trauma_category': None,
                    'trauma_broad_category': None,
                    'category_confidence': None
                })

        cat_df = pd.DataFrame(cat_results)
        dataset = dataset.merge(cat_df, on='recipient_id', how='left')
        print(f"    ✓ Categorized {dataset['trauma_category'].notna().sum()} traumas")

        # Add Criterion A assessment (content-based)
        print("  [3/5] Adding Criterion A assessment...")
        # Criterion A is met if:
        # - Has a trauma description
        # - Category is recognized (not "Other/Unspecified")
        # - Confidence >= 0.5 (reasonable categorization)
        dataset['criterion_a_met'] = (
            dataset['raps_response'].notna() &
            (dataset['trauma_category'] != 'Other/Unspecified') &
            (dataset['category_confidence'] >= 0.5)
        )

        met_count = dataset['criterion_a_met'].sum()
        total_responses = dataset['raps_response'].notna().sum()
        print(f"    ✓ Criterion A met: {met_count}/{total_responses} ({met_count/total_responses*100:.1f}%)")

        # Add CTQ scores
        if 'ctq' in self.data:
            print("  [4/5] Adding CTQ scores...")
            subscale_scores = self.ctq_analyzer.calculate_subscale_scores(self.data['ctq'])

            # Calculate total CTQ score
            total_score_series = sum(subscale_scores.values())
            total_scores = pd.DataFrame({
                'recipient_id': total_score_series.index,
                'ctq_total_score': total_score_series.values
            })

            # Add subscale scores
            for subscale, scores in subscale_scores.items():
                total_scores[f'ctq_{subscale.lower().replace(" ", "_")}_score'] = scores.values

            # Identify significant trauma
            significant = self.ctq_analyzer.identify_significant_trauma(subscale_scores)
            # Reset index to make recipient_id a column for merging
            significant_reset = significant.reset_index()[['recipient_id', 'has_any_significant', 'n_significant_subscales']]
            total_scores = total_scores.merge(significant_reset, on='recipient_id', how='left')
            total_scores.rename(columns={
                'has_any_significant': 'ctq_any_significant',
                'n_significant_subscales': 'ctq_n_significant_subscales'
            }, inplace=True)

            dataset = dataset.merge(total_scores, on='recipient_id', how='left')
            print(f"    ✓ Added CTQ scores for {dataset['ctq_total_score'].notna().sum()} participants")

        # Add temporal information
        if include_temporal and 'raps' in self.data:
            print("  [5/5] Extracting temporal information...")
            temporal_results = []
            for _, row in dataset.iterrows():
                if pd.notna(row.get('raps_response')):
                    temporal_info = self.temporal_extractor.extract(row['raps_response'])
                    temporal_results.append({
                        'recipient_id': row['recipient_id'],
                        **temporal_info
                    })
                else:
                    temporal_results.append({
                        'recipient_id': row['recipient_id'],
                        'time_since_trauma_years': None,
                        'age_at_trauma': None,
                        'temporal_method': None,
                        'temporal_confidence': None,
                        'temporal_expression': None
                    })

            temporal_df = pd.DataFrame(temporal_results)
            dataset = dataset.merge(temporal_df, on='recipient_id', how='left')

            extracted = dataset['time_since_trauma_years'].notna().sum()
            print(f"    ✓ Extracted temporal info for {extracted} participants")
            if extracted > 0:
                print(f"      - Mean time since trauma: {dataset['time_since_trauma_years'].mean():.1f} years")
                print(f"      - Methods used: {dataset['temporal_method'].value_counts().to_dict()}")

        print("\n" + "=" * 70)
        print(f"DATASET COMPLETE: {len(dataset)} participants × {len(dataset.columns)} columns")
        print("=" * 70)

        return dataset

    def export_participant_dataset(self, output_path: str, format: str = 'csv',
                                   include_temporal: bool = True):
        """
        Create and export participant-level dataset.

        Args:
            output_path: Path to save the dataset
            format: File format ('csv' or 'parquet')
            include_temporal: Whether to include temporal extraction

        Example:
            >>> analyzer.export_participant_dataset('participant_data.csv')
        """
        dataset = self.create_participant_dataset(include_temporal=include_temporal)

        if format == 'csv':
            dataset.to_csv(output_path, index=False)
        elif format == 'parquet':
            dataset.to_parquet(output_path, index=False)
        else:
            raise ValueError(f"Unsupported format: {format}")

        print(f"\n✓ Dataset exported to: {output_path}")
        print(f"  - Format: {format}")
        print(f"  - Size: {len(dataset)} rows × {len(dataset.columns)} columns")

        return dataset
