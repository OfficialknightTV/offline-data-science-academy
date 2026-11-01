"""External numerical mechanics: gradient checks, tiny fitting and masked attention."""
import json
from math import exp, tanh
from statistics import mean

def forward(x,p):
    hidden = [tanh(p[0]*x+p[2]),tanh(p[1]*x+p[3])]
    return p[4]*hidden[0]+p[5]*hidden[1]+p[6],hidden

def loss(data,p):
    return mean(.5*(forward(x,p)[0]-y)**2 for x,y in data)

def gradient(data,p):
    g = [0.0]*7
    for x,y in data:
        prediction,h = forward(x,p)
        error = prediction-y
        for j in range(2):
            chain=error*p[4+j]*(1-h[j]**2)
            g[j] += chain*x/len(data)
            g[2+j] += chain/len(data)
            g[4+j] += error*h[j]/len(data)
        g[6] += error/len(data)
    return g

def finite_difference(data,p,epsilon=1e-6):
    result=[]
    for i in range(len(p)):
        plus,minus=p.copy(),p.copy()
        plus[i]+=epsilon;minus[i]-=epsilon
        result.append((loss(data,plus)-loss(data,minus))/(2*epsilon))
    return result

def causal_attention(values):
    # Supplied scalar q=k=v, not learned token embeddings. Stable softmax.
    rows,outputs=[],[]
    for i,q in enumerate(values):
        scores=[q*k for k in values[:i+1]]
        maximum=max(scores)
        weights=[exp(s-maximum) for s in scores]
        weights=[w/sum(weights) for w in weights]
        rows.append(weights+[0.0]*(len(values)-i-1))
        outputs.append(sum(w*v for w,v in zip(weights,values[:i+1])))
    return rows,outputs

def correlate(image,kernel):
    height,width=len(image)-len(kernel)+1,len(image[0])-len(kernel[0])+1
    return [[sum(image[y+i][x+j]*kernel[i][j] for i in range(len(kernel)) for j in range(len(kernel[0]))) for x in range(width)] for y in range(height)]

def run():
    train=[(-1,-1),(-.5,-.5),(.5,.5),(1,1)]
    test=[(-.75,-.75),(.75,.75)]
    initial=[.3,-.2,0.,0.,.4,-.1,0.]
    analytic, numeric=gradient(train,initial),finite_difference(train,initial)
    gradient_error=max(abs(a-b) for a,b in zip(analytic,numeric))
    p=initial.copy()
    for _ in range(200):
        g=gradient(train,p)
        p=[v-.1*d for v,d in zip(p,g)]
    before,after=loss(train,initial),loss(train,p)
    assert gradient_error<1e-6 and after<before
    weights,outputs=causal_attention([1.,2.,3.])
    return {"gradient_max_difference":gradient_error,"train_half_squared_loss_before":before,
            "train_half_squared_loss_after":after,"heldout_half_squared_loss":loss(test,p),
            "cross_correlation":correlate([[1,2,0],[0,1,3],[2,1,0]],[[1,0],[0,-1]]),"iterations":200,"learning_rate":.1,"attention_weights":weights,"attention_outputs":outputs,
            "boundary":"Four fictional scalar training pairs and two held-out points; numerical mechanics, not a trained language/CNN system or deployment-quality model."}

if __name__=="__main__":
    print(json.dumps(run(),indent=2))
