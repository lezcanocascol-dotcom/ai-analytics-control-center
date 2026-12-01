"""One-sided bounded CUSUM; missing days reset continuity."""


def advance(score,accumulated,run,policy):
    if score is None or score<=0:
        return 0.,0,False
    current=max(0.,min(policy['cap'],accumulated+score-policy['drift']))
    streak=run+1 if current>0 else 0
    return current,streak,current>=policy['limit'] and streak>=policy['minimum_run']
