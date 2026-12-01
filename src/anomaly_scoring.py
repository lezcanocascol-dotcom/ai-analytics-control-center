"""Business severity is a heuristic, not a statistical probability."""


def prioritize(relative,volume,volume_floor,persistence,impact,evidence,config):
    scaled=dict(magnitude=min(1,abs(relative or 0)/config['relative_cap']),
                volume=min(1,volume/(max(volume_floor,1)*config['volume_multiplier'])),
                persistence=min(1,persistence/config['persistence_days']),
                impact=min(1,impact/config['impact_cap']))
    score=sum(config['weights'][k]*v for k,v in scaled.items())
    severity=next((k for k in ('CRITICAL','HIGH','MEDIUM') if score>=config['thresholds'][k]),'LOW')
    families={e['family'] for e in evidence}
    # Correlated univariate tests are one family, not independent votes.
    strength='STRONG' if len(families)>=3 else 'CORROBORATED' if len(families)==2 else 'LIMITED'
    return round(score,6),severity,strength
