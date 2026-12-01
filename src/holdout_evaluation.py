"""Freeze verification precedes holdout input or label creation."""
import json
from kpi_engine import hash_file


def verify(root,freeze):
    record=json.loads(freeze.read_text())
    for name,value in record['sha256'].items():
        if hash_file(root/name)!=value:
            raise ValueError(f'Frozen experiment changed: {name}')
    return record


def guard_split(root,split,freeze=None):
    if split=='holdout':
        if freeze is None or not freeze.is_file():
            raise ValueError('Holdout is unavailable before configuration freeze')
        verify(root,freeze)
