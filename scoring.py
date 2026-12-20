def next_score(score, detected, both_closed, decay=1):
    return score + 1 if detected and both_closed else max(0, score - decay)
