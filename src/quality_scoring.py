"""Score deduplicated opportunity failures separately from critical gates."""


def scores(source, weights, issues, opportunities, row_count):
    result=[]
    for dim,w in weights.items():
        units=opportunities.get(dim,{})
        faults={}
        for issue in issues:
            if issue['quality_dimension']==dim and issue['severity']!='INFO':
                domain, keys = issue['_faults']
                faults.setdefault(domain,set()).update(keys)
        denominator=sum(units.values())
        affected=0
        for domain, keys in faults.items():
            if domain not in units or len(keys)>units[domain]:
                raise ValueError(f'Fault count exceeds opportunities: {source}, {dim}, {domain}')
            affected += len(keys)
        value=round(100*(1-affected/denominator),4) if denominator else None
        result.append(dict(source=source,dimension=dim,opportunities=denominator,failed_opportunities=affected,
                           weight=w,score=value,applicable=bool(denominator)))
    applicable=[r for r in result if r['applicable'] and r['weight']>0]
    weight=sum(r['weight'] for r in applicable)
    total=round(sum(r['score']*r['weight'] for r in applicable)/weight,4) if weight and row_count else 0
    return result+[dict(source=source,dimension='Overall',opportunities=None,failed_opportunities=None,
                        weight=weight,score=total,applicable=True)]
