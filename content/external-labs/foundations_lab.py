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
