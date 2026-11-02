# Choose a baseline for the problem

A baseline is the simplest credible method against which every later model is compared. It prevents “complex” from being mistaken for “useful.”

## Match task and baseline

- Regression predicts a number: start with a mean-value baseline or simple linear model.
- Classification predicts a category: start with a majority-class or simple rule baseline.
- Clustering groups similar observations: start by checking whether the chosen features and scale make sense.

The right model depends on error cost, available data, interpretability, and how the prediction will be used. A model with a slightly higher score can be worse if nobody can audit or safely act on it.

## A disciplined workflow

1. Write the decision and target.
2. Establish a baseline.
3. Train only on training data.
4. Compare on held-out data.
5. Review errors by meaningful groups.

## Check yourself

If the target is `paid_late` with values yes or no, identify the task type and a baseline that does not require a package or model runtime.

## Fit a regression and test different outcomes
This external standard-library baseline is deliberately small so every number can be checked. Training x=[1,2,3,4], y=[3,5,7,9] gives x_mean=2.5 and y_mean=6. Least-squares slope=sum((x−x_mean)(y−y_mean))/sum((x−x_mean)^2)=10/5=2; intercept=6−2×2.5=1.

Freeze the fit. Held-out x=[5,6] gives predictions [11,13]. Actual held-out y=[12,12] gives MAE=1. A training-mean baseline predicting 6 has MAE=6 on the same observations. Two held-out cases do not establish general performance. Extrapolating the training relationship is an assumption worth challenging.

## An inspectable classifier
Training inputs [1,2,7,8] have labels [0,0,1,1]. Place a threshold halfway between the largest training negative (2) and smallest training positive (7): threshold=4.5. Held-out [3,6,9] produces [0,1,1]; if actual labels match, accuracy is 1 on those three cases only.

This rule assumes separation on one ordered feature. Overlapping classes, shifted inputs and unequal error costs make it fragile. A real workflow needs feature contracts, suitable splits, confusion matrices and a cost-informed threshold. Retain the majority-class baseline. Classroom accuracy grants no authority for high-stakes decisions.

## One k-means iteration by hand
Points [1,2,8,9] start with centres [1,9]. Assign each to its nearest centre, breaking ties by the earlier centre. Groups are [1,2] and [8,9]; their means give new centres [1.5,8.5]. Sum of squared distances is 0.25+0.25+0.25+0.25=1.

Repeat until stable or a declared iteration limit. Record initial centres, scaling, metric and empty-cluster policy. Different scales and initialisation can change the grouping. It does not establish customer intent.

## External executable lab
Use a disposable folder and a chosen Python 3 environment. Copy this original code into foundations_lab.py; run `python foundations_lab.py` (Windows can use `py -3 foundations_lab.py`). It uses only the standard library, performs no network access or installations, and runs outside the Academy. The source is versioned at content/external-labs/foundations_lab.py.

```python
"""External-only MBANI teaching lab. Standard library; no network or installs."""
from math import sqrt
from statistics import mean, stdev
def linear_fit(x,y):
    xm,ym=mean(x),mean(y)
    denominator=sum((v-xm)**2 for v in x)
    if denominator==0:
        raise ValueError("Training x needs variation.")
    slope=sum((a-xm)*(b-ym) for a,b in zip(x,y))/denominator
    return slope,ym-slope*xm
def mae(actual,predicted):
    if not actual or len(actual)!=len(predicted):
        raise ValueError("Use nonempty aligned observations.")
    return mean(abs(a-p) for a,p in zip(actual,predicted))
def run():
    x,y=[1,2,3,4],[3,5,7,9]
    slope,intercept=linear_fit(x,y)
    held_x,held_y=[5,6],[12,12]
    predicted=[slope*v+intercept for v in held_x]
    baseline=[mean(y)]*len(held_y)
    print("regression",slope,intercept,predicted,mae(held_y,predicted),mae(held_y,baseline))
    train_x,labels=[1,2,7,8],[0,0,1,1]
    threshold=(max(v for v,label in zip(train_x,labels) if label==0)+min(v for v,label in zip(train_x,labels) if label==1))/2
    actual,predicted_labels=[0,1,1],[int(v>=threshold) for v in [3,6,9]]
    print("classification",threshold,predicted_labels,mean(a==p for a,p in zip(actual,predicted_labels)))
    points,centres=[1,2,8,9],[1,9]
    groups=[[v for v in points if min(range(2),key=lambda k:abs(v-centres[k]))==i] for i in range(2)]
    if any(not group for group in groups):
        raise ValueError("Empty cluster: choose a policy.")
    updated=[mean(group) for group in groups]
    inertia=sum((v-updated[i])**2 for i,group in enumerate(groups) for v in group)
    print("clustering",updated,inertia)
    sample=[2,4,6,8]
    print("spread",round(stdev(sample),4),round(stdev(sample)/sqrt(len(sample)),4))
    x,w,target,rate=2,1,3,.1
    gradient=(w*x-target)*x
    new=w-rate*gradient
    print("gradient",gradient,new,round(.5*(new*x-target)**2,2))
if __name__=="__main__":
    run()

```

Expected output:
```text
regression 2.0 1.0 [11.0, 13.0] 1.0 6.0
classification 4.5 [0, 1, 1] 1
clustering [1.5, 8.5] 1.0
spread 2.582 1.291
gradient -2 1.2 0.18
```
Numeric formatting of 1 versus 1.0 can differ. If Python is not found, revisit setup. A zero regression denominator means training x has no variation; do not divide anyway. Keep the Academy database outside the experiment folder.

## Transfer task
Change held-out y to [9,16]. Predictions [11,13] give MAE=2.5; the baseline predicting 6 gives MAE=6.5. Then use clustering points [0,2,10,12] and initial centres [0,12]. Updated centres are [1,11] and inertia=4. Explain both changes and record actual commands and outputs. External library methods can follow, but an API call does not replace split and metric reasoning.

## References
Further external methods: https://scikit-learn.org/stable/modules/linear_model.html and https://scikit-learn.org/stable/modules/clustering.html
