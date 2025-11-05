"""
Unified Trauma Analyzer - Setup Configuration
"""

from setuptools import setup, find_packages
from pathlib import Path

# Read the README file
this_directory = Path(__file__).parent
long_description = (this_directory / "README.md").read_text() if (this_directory / "README.md").exists() else ""

setup(
    name='unified-trauma-analyzer',
    version='1.0.0',
    description='Comprehensive trauma analysis tool for research combining RAPS, LEC, and CTQ data',
    long_description=long_description,
    long_description_content_type='text/markdown',
    author='Research Team',
    author_email='research@institution.edu',
    url='https://github.com/your-org/unified-trauma-analyzer',

    # Package discovery
    packages=find_packages(where='src'),
    package_dir={'': 'src'},

    # Python version requirement
    python_requires='>=3.8',

    # Core dependencies
    install_requires=[
        'pandas>=1.5.0',
        'numpy>=1.23.0',
        'awswrangler>=2.19.0',
        'boto3>=1.26.0',
        'scikit-learn>=1.2.0',
        'scipy>=1.10.0',
        'matplotlib>=3.6.0',
        'seaborn>=0.12.0',
        'matplotlib-venn>=0.11.7',
        'pyarrow>=10.0.0',
    ],

    # Optional dependencies
    extras_require={
        'dev': [
            'pytest>=7.0',
            'pytest-cov>=4.0',
            'black>=22.0',
            'flake8>=5.0',
            'mypy>=1.0',
        ],
        'docs': [
            'sphinx>=5.0',
            'sphinx-rtd-theme>=1.0',
            'nbsphinx>=0.9.0',
        ],
        'nlp': [
            'spacy>=3.5.0',
            'nltk>=3.8.0',
        ],
    },

    # Command-line interface
    entry_points={
        'console_scripts': [
            'uta=unified_trauma_analyzer.cli:main',
        ],
    },

    # Package metadata
    classifiers=[
        'Development Status :: 4 - Beta',
        'Intended Audience :: Science/Research',
        'Topic :: Scientific/Engineering :: Medical Science Apps.',
        'License :: OSI Approved :: MIT License',
        'Programming Language :: Python :: 3',
        'Programming Language :: Python :: 3.8',
        'Programming Language :: Python :: 3.9',
        'Programming Language :: Python :: 3.10',
        'Programming Language :: Python :: 3.11',
    ],

    # Keywords for discovery
    keywords='trauma analysis ptsd childhood-trauma ctq raps lec mental-health research',

    # Include package data
    include_package_data=True,

    # Zip safety
    zip_safe=False,
)
