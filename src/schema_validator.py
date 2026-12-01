"""Read raw CSVs as strings and build typed views without changing evidence."""
import csv
import numpy as np
import pandas as pd


def load_source(path):
    with path.open(newline='',encoding='utf-8-sig') as handle:
        reader = csv.reader(handle, strict=True)
        header = next(reader, [])
        for number, row in enumerate(reader, 2):
            if len(row) != len(header):
                raise ValueError(f'Invalid CSV field count at record {number}')
    if not header:
        return pd.DataFrame(), ['empty header']
    duplicates = sorted({col for col in header if header.count(col)>1})
    return pd.read_csv(path,dtype=str,keep_default_na=False,on_bad_lines='error',index_col=False), duplicates


def is_present(series):
    return series.astype('string').str.strip().fillna('').ne('')


def typed_view(frame, spec, emit):
    view = frame.copy()
    for field, kind in spec.items():
        data = frame[field]
        present = is_present(data)
        emit('DQ03',~present,field,data,'nonblank value')
        if kind in {'integer','decimal'}:
            parsed = pd.to_numeric(data,errors='coerce')
            good = np.isfinite(parsed)
            if kind=='integer':
                good &= parsed.mod(1).eq(0)
            emit('DQ02',present & ~good,field,data,kind)
            view[field] = parsed.where(good)
        elif kind=='date':
            parsed = pd.to_datetime(data,format='%Y-%m-%d',errors='coerce')
            good = parsed.notna() & data.str.fullmatch(r'\d{4}-\d{2}-\d{2}',na=False)
            emit('DQ05',present & ~good,field,data,'valid ISO date')
            view[field] = data.where(good)
    return view
