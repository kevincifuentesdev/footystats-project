"""
Paquete principal del proyecto FootyStats.
"""

from . import connection
from . import dataset
from . import filter
from . import fixture_analysis
from . import rushbet
from . import utilities
from . import verification

__version__ = '0.1.0'

__all__ = [
    'connection',
    'dataset',
    'filter',
    'fixture_analysis',
    'rushbet',
    'utilities',
    'verification',
]
