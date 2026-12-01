"""Exercise the full synthetic pipeline and verify that accidental defects fail validation."""
import json
import shutil
from pathlib import Path

import pandas as pd
import pytest

from src import generate_data

# The CLI modules share imports when executed from src/.
import sys
sys.path.insert(0,str(Path(generate_data.__file__).parent))
from validate_synthetic_data import validate

ROOT = generate_data.ROOT


@pytest.fixture(scope='module')
def dataset():
    return generate_data.load_config(), json.loads((ROOT/'logs/data_generation_log.json').read_text())


def test_delivered_data_and_byte_identical_replay(dataset):
    cfg, log = dataset
    assert validate(ROOT,cfg) == log


def test_rejects_accidental_clean_duplicate(dataset,tmp_path):
    cfg, _ = dataset
    shutil.copytree(ROOT/'data',tmp_path/'data')
    path = tmp_path/'data/clean/ga4_daily.csv'
    frame = pd.read_csv(path)
    pd.concat([frame,frame.iloc[:1]]).to_csv(path,index=False)
    with pytest.raises(ValueError,match='ga4_daily: null or duplicate'):
        validate(tmp_path,cfg,replay=False)
