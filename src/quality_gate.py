"""Partition input without silent losses and keep the gate separate from scoring."""
import pandas as pd


def partition(original, normalized, row_reasons, blockers, issues, source):
    all_rows = set(original.index)
    quarantined = set(row_reasons) | (all_rows if blockers else set())
    valid = normalized.loc[~normalized.index.isin(quarantined)].copy()
    quarantine = original.loc[original.index.isin(quarantined)].copy()
    quarantine.insert(0,'_input_row',quarantine.index+2)
    quarantine.insert(1,'_rule_ids',[';'.join(sorted(set(row_reasons.get(i,())) | blockers)) for i in quarantine.index])
    assert len(original) == len(valid)+len(quarantine)
    severity = {i['severity'] for i in issues}
    gate = 'FAILED' if 'CRITICAL' in severity else 'PASSED_WITH_WARNINGS' if 'WARNING' in severity else 'PASSED'
    rec = dict(source=source,input_rows=len(original),validated_rows=len(valid),quarantine_rows=len(quarantine),
               affected_rows=len({i['_row'] for i in issues if i['_row'] is not None and i['severity']!='INFO'}),
               balanced=True,gate=gate,source_blocked=bool(blockers),source_blocker_ids=';'.join(sorted(blockers)),
               kpi_eligible=gate!='FAILED')
    return valid,quarantine,rec
