"""Trauma Data Visualization - Publication-ready plots for analysis results."""

import matplotlib.pyplot as plt
import seaborn as sns
import pandas as pd
import numpy as np
from pathlib import Path
from typing import Dict, Optional, List, Tuple
import warnings

warnings.filterwarnings('ignore')


class TraumaPlotter:
    """Generate publication-ready visualizations for trauma analysis results."""

    def __init__(self, style='seaborn-v0_8-darkgrid', figsize=(12, 8), dpi=300):
        """
        Initialize the plotter with styling options.

        Args:
            style: Matplotlib style to use
            figsize: Default figure size (width, height)
            dpi: Resolution for saved figures
        """
        plt.style.use(style)
        sns.set_palette("husl")
        self.default_figsize = figsize
        self.dpi = dpi
        self.colors = {
            'primary': '#2E86AB',
            'secondary': '#A23B72',
            'success': '#06A77D',
            'warning': '#F18F01',
            'danger': '#C73E1D',
            'neutral': '#6C757D'
        }

    def plot_all(self, results: Dict, output_dir: str = 'figures/'):
        """
        Generate all visualizations for the analysis results.

        Args:
            results: Analysis results dictionary from UnifiedTraumaAnalyzer
            output_dir: Directory to save figures
        """
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)

        print("\n" + "=" * 70)
        print("GENERATING VISUALIZATIONS")
        print("=" * 70)

        # CTQ visualizations
        if 'ctq' in results and results['ctq']:
            print("\n[1/4] Generating CTQ visualizations...")
            self.plot_ctq_analysis(results, output_dir)
            print("  ✓ CTQ plots complete")

        # Category visualizations
        if 'categorization' in results and results['categorization']:
            print("\n[2/4] Generating trauma category visualizations...")
            self.plot_categories(results, output_dir)
            print("  ✓ Category plots complete")

        # Childhood trauma dashboard (if available)
        if 'childhood_narrative' in results and results['childhood_narrative']:
            print("\n[3/4] Generating childhood trauma dashboard...")
            self.plot_childhood_dashboard(results, output_dir)
            print("  ✓ Childhood dashboard complete")

        # Comprehensive dashboard
        print("\n[4/4] Generating comprehensive dashboard...")
        self.plot_comprehensive_dashboard(results, output_dir)
        print("  ✓ Comprehensive dashboard complete")

        print("\n" + "=" * 70)
        print("VISUALIZATION COMPLETE")
        print("=" * 70)
        print(f"\nAll figures saved to: {output_path.absolute()}")

    def plot_ctq_analysis(self, results: Dict, output_dir: str = 'figures/'):
        """Generate CTQ-specific visualizations."""
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)

        ctq_results = results['ctq']

        # 1. Prevalence bar chart
        self._plot_ctq_prevalence(ctq_results, output_path)

        # 2. Score distributions
        self._plot_ctq_distributions(ctq_results, output_path)

        # 3. Participant heatmap
        self._plot_ctq_heatmap(ctq_results, output_path)

        # 4. Correlation matrix
        self._plot_ctq_correlations(ctq_results, output_path)

    def _plot_ctq_prevalence(self, ctq_results: Dict, output_path: Path):
        """Bar chart of CTQ subscale prevalence rates."""
        fig, ax = plt.subplots(figsize=(10, 6))

        subscales = list(ctq_results['subscale_prevalence'].keys())
        prevalence = [ctq_results['subscale_prevalence'][s] * 100 for s in subscales]

        bars = ax.barh(subscales, prevalence, color=self.colors['primary'])

        # Highlight bars above 50% (majority prevalence)
        for i, (bar, prev) in enumerate(zip(bars, prevalence)):
            if prev >= 50:
                bar.set_color(self.colors['warning'])

        # Add 50% reference line for context
        ax.axvline(50, color=self.colors['neutral'], linestyle=':',
                   linewidth=1.5, alpha=0.5, label='50% Reference')

        ax.set_xlabel('Prevalence (%)', fontsize=12, fontweight='bold')
        ax.set_ylabel('CTQ Subscale', fontsize=12, fontweight='bold')
        ax.set_title('CTQ Childhood Trauma Prevalence by Subscale\n(% of participants with score ≥ 13)',
                     fontsize=14, fontweight='bold', pad=20)

        # Add value labels
        for i, (subscale, prev) in enumerate(zip(subscales, prevalence)):
            ax.text(prev + 2, i, f'{prev:.1f}%', va='center', fontweight='bold')

        ax.set_xlim(0, max(prevalence) * 1.15)
        ax.legend(loc='lower right')
        plt.tight_layout()

        output_file = output_path / 'ctq_prevalence_bar.png'
        plt.savefig(output_file, dpi=self.dpi, bbox_inches='tight')
        plt.close()
        print(f"    → Saved: {output_file.name}")

    def _plot_ctq_distributions(self, ctq_results: Dict, output_path: Path):
        """Box/violin plots of CTQ score distributions."""
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6))

        subscales = list(ctq_results['subscale_means'].keys())
        means = [ctq_results['subscale_means'][s] for s in subscales]

        # Get subscale scores for distribution
        subscale_scores = ctq_results.get('subscale_scores', {})

        # Left panel: Mean scores with error bars
        ax1.barh(subscales, means, color=self.colors['secondary'])
        ax1.axvline(13, color=self.colors['danger'], linestyle='--',
                    linewidth=2, label='Clinical Cutoff')

        # Highlight means above cutoff
        for i, (subscale, mean) in enumerate(zip(subscales, means)):
            if mean >= 13:
                ax1.barh(subscale, mean, color=self.colors['warning'])

        ax1.set_xlabel('Mean Score', fontsize=12, fontweight='bold')
        ax1.set_ylabel('CTQ Subscale', fontsize=12, fontweight='bold')
        ax1.set_title('Mean CTQ Subscale Scores', fontsize=13, fontweight='bold')
        ax1.legend()

        # Right panel: Score ranges
        if subscale_scores:
            # Prepare data for box plot
            plot_data = []
            plot_labels = []
            for subscale in subscales:
                if subscale in subscale_scores:
                    scores = subscale_scores[subscale].dropna()
                    plot_data.append(scores)
                    plot_labels.append(subscale)

            if plot_data:
                bp = ax2.boxplot(plot_data, labels=plot_labels,
                                vert=False, patch_artist=True)

                # Color boxes
                for patch in bp['boxes']:
                    patch.set_facecolor(self.colors['primary'])
                    patch.set_alpha(0.7)

                ax2.axvline(13, color=self.colors['danger'], linestyle='--',
                           linewidth=2, label='Clinical Cutoff')
                ax2.set_xlabel('Score', fontsize=12, fontweight='bold')
                ax2.set_title('CTQ Score Distributions', fontsize=13, fontweight='bold')
                ax2.legend()

        plt.suptitle('CTQ Childhood Trauma Assessment',
                     fontsize=14, fontweight='bold', y=1.02)
        plt.tight_layout()

        output_file = output_path / 'ctq_score_distributions.png'
        plt.savefig(output_file, dpi=self.dpi, bbox_inches='tight')
        plt.close()
        print(f"    → Saved: {output_file.name}")

    def _plot_ctq_heatmap(self, ctq_results: Dict, output_path: Path):
        """Heatmap of participant CTQ profiles."""
        significant_trauma = ctq_results.get('significant_trauma')

        if significant_trauma is None or len(significant_trauma) == 0:
            print("    ⚠ Skipping heatmap: No significant trauma data")
            return

        # Extract score columns
        score_cols = [col for col in significant_trauma.columns if col.endswith('_score')]

        if len(score_cols) == 0:
            print("    ⚠ Skipping heatmap: No score columns found")
            return

        # Get subset of participants for visualization (limit to 50 for readability)
        n_participants = min(50, len(significant_trauma))
        plot_data = significant_trauma[score_cols].head(n_participants).copy()

        # Ensure all data is numeric and handle NaNs
        plot_data = plot_data.apply(pd.to_numeric, errors='coerce')
        plot_data = plot_data.fillna(0)

        # Explicitly convert to float64
        plot_data = plot_data.astype(np.float64)

        # Reset index to use simple integers
        plot_data = plot_data.reset_index(drop=True)

        # Clean column names
        clean_cols = [col.replace('_score', '') for col in score_cols]
        plot_data.columns = clean_cols

        # Verify we have numeric data
        if plot_data.empty or plot_data.shape[0] == 0:
            print("    ⚠ Skipping heatmap: No valid numeric data")
            return

        fig, ax = plt.subplots(figsize=(10, max(8, n_participants * 0.3)))

        sns.heatmap(plot_data.T, cmap='RdYlGn_r', center=13,
                   vmin=5, vmax=25, cbar_kws={'label': 'CTQ Score'},
                   linewidths=0.5, linecolor='white', ax=ax)

        ax.set_xlabel('Participant', fontsize=12, fontweight='bold')
        ax.set_ylabel('CTQ Subscale', fontsize=12, fontweight='bold')
        ax.set_title(f'CTQ Trauma Profiles (First {n_participants} Participants)\nClinical Cutoff = 13',
                     fontsize=14, fontweight='bold', pad=20)

        plt.tight_layout()

        output_file = output_path / 'ctq_participant_heatmap.png'
        plt.savefig(output_file, dpi=self.dpi, bbox_inches='tight')
        plt.close()
        print(f"    → Saved: {output_file.name}")

    def _plot_ctq_correlations(self, ctq_results: Dict, output_path: Path):
        """Correlation matrix between CTQ subscales."""
        subscale_scores = ctq_results.get('subscale_scores', {})

        if not subscale_scores:
            print("    ⚠ Skipping correlations: No subscale scores available")
            return

        # Create DataFrame from subscale scores
        scores_df = pd.DataFrame(subscale_scores)

        if scores_df.empty:
            print("    ⚠ Skipping correlations: Empty scores DataFrame")
            return

        # Calculate correlation matrix
        corr_matrix = scores_df.corr()

        fig, ax = plt.subplots(figsize=(10, 8))

        sns.heatmap(corr_matrix, annot=True, fmt='.2f', cmap='coolwarm',
                   center=0, vmin=-1, vmax=1, square=True,
                   cbar_kws={'label': 'Correlation Coefficient'},
                   linewidths=1, linecolor='white', ax=ax)

        ax.set_title('CTQ Subscale Correlations\n(Co-occurring Trauma Types)',
                     fontsize=14, fontweight='bold', pad=20)

        plt.tight_layout()

        output_file = output_path / 'ctq_correlation_matrix.png'
        plt.savefig(output_file, dpi=self.dpi, bbox_inches='tight')
        plt.close()
        print(f"    → Saved: {output_file.name}")

    def plot_categories(self, results: Dict, output_dir: str = 'figures/'):
        """Generate trauma category visualizations."""
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)

        cat_results = results['categorization']

        # 1. Category frequency bar chart
        self._plot_category_bars(cat_results, output_path)

        # 2. Top categories pie chart
        self._plot_category_pie(cat_results, output_path)

    def _plot_category_bars(self, cat_results: Dict, output_path: Path):
        """Horizontal bar chart of trauma categories."""
        category_counts = cat_results['category_counts']

        # Sort by frequency
        sorted_cats = sorted(category_counts.items(), key=lambda x: x[1], reverse=True)

        # Take top 15 categories
        top_n = 15
        categories = [cat for cat, _ in sorted_cats[:top_n]]
        counts = [count for _, count in sorted_cats[:top_n]]
        total = sum(category_counts.values())
        percentages = [(count / total) * 100 for count in counts]

        fig, ax = plt.subplots(figsize=(12, 8))

        bars = ax.barh(categories, counts, color=self.colors['primary'])

        # Highlight "Other/Unspecified"
        for i, cat in enumerate(categories):
            if 'Other' in cat or 'Unspecified' in cat:
                bars[i].set_color(self.colors['neutral'])

        ax.set_xlabel('Number of Participants', fontsize=12, fontweight='bold')
        ax.set_ylabel('Trauma Category', fontsize=12, fontweight='bold')
        ax.set_title(f'Trauma Category Distribution (Top {top_n})\nTotal: {total} trauma descriptions',
                     fontsize=14, fontweight='bold', pad=20)

        # Add value labels with percentages
        for i, (count, pct) in enumerate(zip(counts, percentages)):
            ax.text(count + max(counts) * 0.02, i, f'{count} ({pct:.1f}%)',
                   va='center', fontweight='bold')

        ax.set_xlim(0, max(counts) * 1.2)
        plt.tight_layout()

        output_file = output_path / 'trauma_categories_bar.png'
        plt.savefig(output_file, dpi=self.dpi, bbox_inches='tight')
        plt.close()
        print(f"    → Saved: {output_file.name}")

    def _plot_category_pie(self, cat_results: Dict, output_path: Path):
        """Pie chart of top trauma categories."""
        category_counts = cat_results['category_counts']

        # Get top 8 categories + "Other"
        sorted_cats = sorted(category_counts.items(), key=lambda x: x[1], reverse=True)
        top_n = 8

        categories = []
        counts = []

        for i, (cat, count) in enumerate(sorted_cats):
            if i < top_n:
                categories.append(cat)
                counts.append(count)
            else:
                # Aggregate remaining
                if 'All Other Categories' not in categories:
                    categories.append('All Other Categories')
                    counts.append(count)
                else:
                    counts[-1] += count

        fig, ax = plt.subplots(figsize=(12, 8))

        colors_list = [self.colors['primary'], self.colors['secondary'],
                      self.colors['success'], self.colors['warning'],
                      self.colors['danger'], '#8B4789', '#2A9D8F', '#E76F51',
                      self.colors['neutral']]

        wedges, texts, autotexts = ax.pie(counts, labels=categories, autopct='%1.1f%%',
                                          startangle=90, colors=colors_list,
                                          textprops={'fontsize': 10, 'fontweight': 'bold'})

        # Enhance autotext
        for autotext in autotexts:
            autotext.set_color('white')
            autotext.set_fontsize(11)

        ax.set_title('Trauma Category Distribution (Top Categories)',
                     fontsize=14, fontweight='bold', pad=20)

        plt.tight_layout()

        output_file = output_path / 'trauma_categories_pie.png'
        plt.savefig(output_file, dpi=self.dpi, bbox_inches='tight')
        plt.close()
        print(f"    → Saved: {output_file.name}")

    def plot_childhood_dashboard(self, results: Dict, output_dir: str = 'figures/'):
        """Generate childhood trauma analysis dashboard."""
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)

        # This will be a 4-panel dashboard
        fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(16, 12))

        # Panel 1: CTQ prevalence (if available)
        if 'ctq' in results and results['ctq']:
            self._plot_ctq_prevalence_mini(results['ctq'], ax1)
        else:
            ax1.text(0.5, 0.5, 'CTQ Data Not Available',
                    ha='center', va='center', fontsize=14)
            ax1.set_xticks([])
            ax1.set_yticks([])

        # Panel 2: Narrative detection results
        if 'childhood_narrative' in results and results['childhood_narrative']:
            self._plot_narrative_detection(results['childhood_narrative'], ax2)
        else:
            ax2.text(0.5, 0.5, 'Narrative Detection Not Available',
                    ha='center', va='center', fontsize=14)
            ax2.set_xticks([])
            ax2.set_yticks([])

        # Panel 3: Developmental stages (if narrative available)
        if 'childhood_narrative' in results and results['childhood_narrative']:
            self._plot_developmental_stages(results['childhood_narrative'], ax3)
        else:
            ax3.text(0.5, 0.5, 'Developmental Stage Data Not Available',
                    ha='center', va='center', fontsize=14)
            ax3.set_xticks([])
            ax3.set_yticks([])

        # Panel 4: Childhood trauma categories
        if 'categorization' in results and results['categorization']:
            self._plot_childhood_categories(results['categorization'], ax4)
        else:
            ax4.text(0.5, 0.5, 'Category Data Not Available',
                    ha='center', va='center', fontsize=14)
            ax4.set_xticks([])
            ax4.set_yticks([])

        plt.suptitle('Childhood Trauma Analysis Dashboard',
                     fontsize=16, fontweight='bold', y=0.995)
        plt.tight_layout()

        output_file = output_path / 'childhood_dashboard.png'
        plt.savefig(output_file, dpi=self.dpi, bbox_inches='tight')
        plt.close()
        print(f"    → Saved: {output_file.name}")

    def _plot_ctq_prevalence_mini(self, ctq_results: Dict, ax):
        """Mini CTQ prevalence for dashboard."""
        subscales = list(ctq_results['subscale_prevalence'].keys())
        prevalence = [ctq_results['subscale_prevalence'][s] * 100 for s in subscales]

        bars = ax.barh(subscales, prevalence, color=self.colors['primary'])

        for i, prev in enumerate(prevalence):
            if prev >= 50:
                bars[i].set_color(self.colors['warning'])

        ax.axvline(50, color=self.colors['neutral'], linestyle=':', linewidth=1.5, alpha=0.5)
        ax.set_xlabel('Prevalence (%)', fontsize=10, fontweight='bold')
        ax.set_title('CTQ Subscale Prevalence', fontsize=12, fontweight='bold')

    def _plot_narrative_detection(self, narrative_results: Dict, ax):
        """Narrative detection summary."""
        detected = narrative_results.get('childhood_detected_n', 0)
        total = narrative_results.get('n_analyzed', 0)
        rate = narrative_results.get('detection_rate', 0) * 100

        # Simple bar chart
        categories = ['Childhood\nDetected', 'Adult/\nUnspecified']
        counts = [detected, total - detected]

        bars = ax.bar(categories, counts, color=[self.colors['warning'], self.colors['primary']])

        ax.set_ylabel('Number of Participants', fontsize=10, fontweight='bold')
        ax.set_title(f'Narrative Childhood Detection\n({rate:.1f}% detected)',
                    fontsize=12, fontweight='bold')

        # Add value labels
        for bar, count in zip(bars, counts):
            height = bar.get_height()
            ax.text(bar.get_x() + bar.get_width()/2., height,
                   f'{int(count)}', ha='center', va='bottom', fontweight='bold')

    def _plot_developmental_stages(self, narrative_results: Dict, ax):
        """Developmental stage distribution."""
        results_df = narrative_results.get('results', pd.DataFrame())

        if results_df.empty or 'developmental_stage' not in results_df.columns:
            ax.text(0.5, 0.5, 'No Stage Data', ha='center', va='center')
            return

        # Count developmental stages (only for detected childhood trauma)
        childhood_df = results_df[results_df['is_childhood_trauma'] == True]
        stage_counts = childhood_df['developmental_stage'].value_counts()

        if len(stage_counts) == 0:
            ax.text(0.5, 0.5, 'No Stages Identified', ha='center', va='center')
            return

        ax.bar(range(len(stage_counts)), stage_counts.values, color=self.colors['secondary'])
        ax.set_xticks(range(len(stage_counts)))
        ax.set_xticklabels(stage_counts.index, rotation=45, ha='right')
        ax.set_ylabel('Count', fontsize=10, fontweight='bold')
        ax.set_title('Developmental Stage Distribution', fontsize=12, fontweight='bold')

    def _plot_childhood_categories(self, cat_results: Dict, ax):
        """Childhood-related trauma categories."""
        # Filter for childhood-related categories
        childhood_keywords = ['Childhood', 'childhood', 'Neglect', 'School']

        category_counts = cat_results['category_counts']
        childhood_cats = {cat: count for cat, count in category_counts.items()
                         if any(kw in cat for kw in childhood_keywords)}

        if len(childhood_cats) == 0:
            ax.text(0.5, 0.5, 'No Childhood Categories', ha='center', va='center')
            ax.set_xticks([])
            ax.set_yticks([])
            return

        sorted_cats = sorted(childhood_cats.items(), key=lambda x: x[1], reverse=True)
        categories = [cat for cat, _ in sorted_cats]
        counts = [count for _, count in sorted_cats]

        ax.barh(categories, counts, color=self.colors['success'])
        ax.set_xlabel('Count', fontsize=10, fontweight='bold')
        ax.set_title('Childhood-Related Categories', fontsize=12, fontweight='bold')

    def plot_comprehensive_dashboard(self, results: Dict, output_dir: str = 'figures/'):
        """Generate comprehensive 2×3 summary dashboard."""
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)

        fig = plt.figure(figsize=(18, 12))
        gs = fig.add_gridspec(2, 3, hspace=0.3, wspace=0.3)

        # Panel 1: CTQ prevalence
        ax1 = fig.add_subplot(gs[0, 0])
        if 'ctq' in results and results['ctq']:
            self._plot_ctq_prevalence_mini(results['ctq'], ax1)

        # Panel 2: Top trauma categories
        ax2 = fig.add_subplot(gs[0, 1])
        if 'categorization' in results and results['categorization']:
            self._plot_top_categories_mini(results['categorization'], ax2)

        # Panel 3: Data availability
        ax3 = fig.add_subplot(gs[0, 2])
        self._plot_data_availability(results, ax3)

        # Panel 4: Sample statistics
        ax4 = fig.add_subplot(gs[1, 0])
        self._plot_sample_stats(results, ax4)

        # Panel 5: CTQ scores distribution (if available)
        ax5 = fig.add_subplot(gs[1, 1])
        if 'ctq' in results and results['ctq']:
            self._plot_ctq_summary_mini(results['ctq'], ax5)

        # Panel 6: Key findings text
        ax6 = fig.add_subplot(gs[1, 2])
        self._plot_key_findings(results, ax6)

        plt.suptitle('Unified Trauma Analysis - Comprehensive Summary',
                     fontsize=16, fontweight='bold', y=0.995)

        output_file = output_path / 'comprehensive_dashboard.png'
        plt.savefig(output_file, dpi=self.dpi, bbox_inches='tight')
        plt.close()
        print(f"    → Saved: {output_file.name}")

    def _plot_top_categories_mini(self, cat_results: Dict, ax):
        """Mini version of top categories."""
        category_counts = cat_results['category_counts']
        sorted_cats = sorted(category_counts.items(), key=lambda x: x[1], reverse=True)

        top_n = 8
        categories = [cat[:25] for cat, _ in sorted_cats[:top_n]]  # Truncate long names
        counts = [count for _, count in sorted_cats[:top_n]]

        ax.barh(categories, counts, color=self.colors['primary'])
        ax.set_xlabel('Count', fontsize=10, fontweight='bold')
        ax.set_title('Top Trauma Categories', fontsize=12, fontweight='bold')
        ax.invert_yaxis()

    def _plot_data_availability(self, results: Dict, ax):
        """Data availability across sources."""
        data_avail = results.get('data_availability', {})

        sources = ['RAPS', 'LEC', 'CTQ']
        counts = [
            data_avail.get('has_raps', 0),
            data_avail.get('has_lec', 0),
            data_avail.get('has_ctq', 0)
        ]

        bars = ax.bar(sources, counts, color=[self.colors['primary'],
                                              self.colors['secondary'],
                                              self.colors['success']])

        ax.set_ylabel('Participants', fontsize=10, fontweight='bold')
        ax.set_title('Data Availability by Source', fontsize=12, fontweight='bold')

        # Add value labels
        for bar, count in zip(bars, counts):
            height = bar.get_height()
            ax.text(bar.get_x() + bar.get_width()/2., height,
                   f'{int(count)}', ha='center', va='bottom', fontweight='bold')

    def _plot_sample_stats(self, results: Dict, ax):
        """Key sample statistics."""
        ax.axis('off')

        n_participants = results.get('n_participants', 0)

        stats_text = f"""
        SAMPLE CHARACTERISTICS

        Total Participants: {n_participants}

        Data Sources:
        """

        data_avail = results.get('data_availability', {})
        if data_avail:
            stats_text += f"\n  • RAPS: {data_avail.get('has_raps', 0)} participants"
            stats_text += f"\n  • LEC: {data_avail.get('has_lec', 0)} participants"
            stats_text += f"\n  • CTQ: {data_avail.get('has_ctq', 0)} participants"

        ax.text(0.1, 0.5, stats_text, fontsize=11, family='monospace',
               verticalalignment='center')

    def _plot_ctq_summary_mini(self, ctq_results: Dict, ax):
        """Mini CTQ summary statistics."""
        subscales = list(ctq_results['subscale_means'].keys())
        means = [ctq_results['subscale_means'][s] for s in subscales]

        bars = ax.barh(subscales, means, color=self.colors['secondary'])

        # Highlight above cutoff
        for i, mean in enumerate(means):
            if mean >= 13:
                bars[i].set_color(self.colors['warning'])

        ax.axvline(13, color=self.colors['danger'], linestyle='--', linewidth=2)
        ax.set_xlabel('Mean Score', fontsize=10, fontweight='bold')
        ax.set_title('CTQ Mean Subscale Scores', fontsize=12, fontweight='bold')

    def _plot_key_findings(self, results: Dict, ax):
        """Key findings summary text."""
        ax.axis('off')

        findings_text = "KEY FINDINGS\n\n"

        # CTQ findings
        if 'ctq' in results and results['ctq']:
            ctq_rate = results['ctq']['any_significant_rate'] * 100
            findings_text += f"CTQ:\n  • {ctq_rate:.1f}% with significant\n    childhood trauma\n\n"

        # Category findings
        if 'categorization' in results and results['categorization']:
            top_cat = results['categorization']['top_category']
            findings_text += f"Trauma:\n  • Most common:\n    {top_cat[:30]}\n\n"

        # Sample size
        findings_text += f"Sample:\n  • N = {results.get('n_participants', 0)}\n"

        ax.text(0.1, 0.5, findings_text, fontsize=11, family='monospace',
               verticalalignment='center')
