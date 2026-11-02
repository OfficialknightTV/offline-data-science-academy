# Technical answer checks

Statistics changed case: mean difference 3, with four of twenty assignments at least as extreme, so p=.20 under the stated random-assignment model. This does not establish practical importance, causation for observational groups or a reliable small-sample normal confidence interval.

Model: slope 2, intercept 1, training-mean baseline 10. Validation model MAE .5, baseline 9.5; held-out test model MAE .5, baseline 13.5. Changed training targets +1: slope stays 2, intercept becomes 2; validation predictions [20,22] produce MAE 1.5. If comparing to the changed training mean 11, validation baseline MAE is 8.5. Do not refit on the test set.

Rolling one-step errors 2,1,2,3 average 2. Fixed-origin predictions [17,17,17,17] have errors 2,3,5,8, average 4.5. Delayed outcomes change which latest value is actually available.

Text: TP=FP=FN=TN=1. 'not broken' is the false positive; 'delivery never arrived' is the false negative. Labels and ambiguous cases need review; a negation patch is not proven by one success.

Retrieval: refund window score 2/sqrt(14), approximately .5345. shipping delivery score 2/sqrt(10), approximately .6325. No overlap gives zero and no result. 'receipt window' matches policy-current using its two overlapping terms; inspect the exact source for any claim.

Neural reference: finite-difference maximum derivative discrepancy about 1.23e-11; train half-squared loss decreases from .23284 to .0009338, held-out about .0004598. Small numeric differences across platforms are acceptable. The changed bottom-right kernel result is -3. Causal attention first output is exactly 1 and remains unchanged when a later value changes; second output about 1.8808 also remains unchanged.

Release worked: 4 raw, 3 accepted, 1 rejected; five observed labels, one missing; MAE .4, P95 140 ms. Independent stops for source m versus model km. Difficult has duplicated accepted L2 and missing L3 despite balanced row counts. No actual deployment or human approval occurred.
