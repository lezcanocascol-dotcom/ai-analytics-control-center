"""Evaluate observed exposure and an impact proxy in each KPI's natural units."""
import numpy as np


def exposure(operands,history,profile,settings,scale):
    ratios=[]
    for key in profile['volume']:
        expected=np.nanmedian(history[key]) if np.isfinite(history[key]).any() else np.nan
        current=operands[key]
        if key in ('revenue','conversions') and profile['direction']=='down' and key==profile['operands'][0]:
            current=np.fmax(current,expected)
        floor=settings[key]*scale
        if not np.isfinite(current) or current<floor:
            return False,f'{key} below {floor:g} or unavailable',0
        ratios.append(float(current/floor))
    return True,'',min(ratios)


def materialize(kpi,observed,expected,operands,past,profile,scale):
    absolute=observed-expected
    relative=absolute/abs(expected) if expected else None
    eligible_direction=absolute>0 if profile['direction']=='up' else absolute<0
    magnitude=relative is not None and abs(relative)>=profile['relative']*scale and abs(absolute)>=profile['absolute']*scale
    factor=operands[profile['operands'][1]] if len(profile['operands'])==2 else 1
    impact=abs(absolute)*factor
    # CPA/CPC: excess cost at observed volume. CTR: click equivalent; ROAS: attributed value gap.
    return bool(magnitude and eligible_direction and impact>=profile['impact_floor']*scale),relative,float(impact)
