# ML data splits and leakage

A model must be evaluated on examples that were not used to choose its rules. A training set supports fitting; a validation set supports choices; a held-out test set provides a final estimate. The names matter less than the discipline: decide what information is available at prediction time and keep later evidence out of model choices.

## A repeatable workflow

1. Write the prediction moment and target before opening the features.
2. Separate training and evaluation rows using a rule that matches deployment, such as time order or a person-level split.
3. Fit transformations and thresholds using training data only.
4. Use validation evidence for planned comparisons, then report the untouched test result once.
5. Check for duplicate people, future timestamps, target-derived fields, and preprocessing fitted across all rows.

Leakage is information that would not be available at the prediction moment. A delivery confirmation is leakage for a before-shipping prediction. A random row split can also leak when the same person or repeated event appears on both sides.

## Common mistakes and troubleshooting

Do not tune a threshold against the test set, report the best of many unrecorded trials, or call a random split fair when time or people are shared. If a score looks implausibly high, inspect feature timestamps, duplicate entities, and the split rule before celebrating.

## Check yourself

Write down the prediction moment, the target, and one field that must be excluded because it arrives later. Then explain which rows are allowed to influence the final report.

## Your turn

Complete the leakage exercise and independently describe a split for a time-ordered process. Save the split rule and one limitation in Notes.
