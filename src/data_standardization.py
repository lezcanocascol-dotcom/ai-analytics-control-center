"""Allow only unambiguous canonical formatting from campaign references."""
import pandas as pd

FIELDS = ('source','medium','channel')


def normalize(frame, source, campaigns):
    result = frame.copy()
    changes = []
    if source!='ga4_daily' or not set((*FIELDS,'campaign')).issubset(frame):
        return result,changes
    lookup = campaigns.set_index('campaign_name')
    canonical = {f: frame.campaign.map(lookup[f]) for f in FIELDS}
    matches = pd.Series(True,index=frame.index)
    for field,value in canonical.items():
        matches &= value.notna() & frame[field].str.strip().str.casefold().eq(value.str.casefold())
    for field,value in canonical.items():
        for idx in frame.index[matches & frame[field].ne(value)]:
            changes.append((idx,field,frame.at[idx,field],value.at[idx]))
            result.at[idx,field] = value.at[idx]
    return result,changes
