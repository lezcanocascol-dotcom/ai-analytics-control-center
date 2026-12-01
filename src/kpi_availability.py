"""Gate checks and explicit KPI value states."""


def authorize(entry):
    return entry.get('gate') in {'PASSED','PASSED_WITH_WARNINGS'} and entry.get('kpi_eligible') is True


def blockers(required, gate):
    return '; '.join(f'{name}: {gate.get(name,{}).get("gate","MISSING")} '
                     f'({gate.get(name,{}).get("reason") or "not authorized"})'
                     for name in required if not authorize(gate.get(name,{})))


def compute(numerator,denominator=None,*,has_denominator=False,scale=1,blocked='',applicable=True,complete=True):
    if not applicable:
        return None,'NOT_APPLICABLE','metric does not apply to this grain'
    if blocked:
        return None,'UNAVAILABLE',blocked
    if not complete:
        return None,'INCOMPLETE_PERIOD','missing calendar or source coverage'
    if numerator is None or (has_denominator and denominator is None):
        return None,'NULL_INPUT','required observed operand is null'
    if has_denominator and denominator==0:
        return None,'ZERO_DENOMINATOR','observed denominator is zero'
    return (numerator/denominator*scale if has_denominator else numerator),'AVAILABLE',''
