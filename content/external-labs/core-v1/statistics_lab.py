"""Small exact randomisation calculation; external standard-library example."""
from itertools import combinations
import json
from math import sqrt
from statistics import mean, variance

def compare(control, treatment):
    if len(control) != 3 or len(treatment) != 3:
        raise ValueError('This teaching example enumerates three versus three observations.')
    values = control + treatment
    difference = mean(treatment) - mean(control)
    se = sqrt(variance(control)/3 + variance(treatment)/3)
    statistics = []
    for chosen in combinations(range(6), 3):
        selected = set(chosen)
        a = [v for i,v in enumerate(values) if i in selected]
        b = [v for i,v in enumerate(values) if i not in selected]
        statistics.append(mean(a)-mean(b))
    extreme = sum(abs(value) >= abs(difference)-1e-12 for value in statistics)
    return {'difference':difference,'estimated_standard_error':se,
            'assignments':len(statistics),'at_least_as_extreme':extreme,
            'two_sided_randomisation_p':extreme/len(statistics),
            'boundary':'Only a fixed six-value classroom random-assignment model with the stated statistic. Exchangeability/design assumptions are required; observational groups do not establish causation.'}

if __name__ == '__main__':
    print(json.dumps(compare([1,2,3],[2,4,6]), indent=2))
