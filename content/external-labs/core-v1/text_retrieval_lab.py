"""Raw text to fixed vocabulary, errors and lexical retrieval; no model/API."""
from collections import Counter
import json
from math import sqrt
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent

def tokens(text):
    # English-oriented mechanical baseline: no stemming or meaning/negation model.
    return re.findall(r"[a-z]+", text.lower())

def cosine(a,b):
    denominator = sqrt(sum(v*v for v in a.values()))*sqrt(sum(v*v for v in b.values()))
    return sum(v*b.get(k,0) for k,v in a.items())/denominator if denominator else 0.0

def retrieve(query, corpus, minimum=.2):
    permitted = [d for d in corpus if d["allowed"] and d["current"]]
    q = Counter(tokens(query))
    ranked = [{"id":d["id"],"version":d["version"],"title":d["title"],"text":d["text"],
               "score":cosine(q,Counter(tokens(d["text"])))} for d in permitted]
    ranked.sort(key=lambda d:(-d["score"],d["id"]))
    return ranked[:1] if ranked and ranked[0]["score"] >= minimum else []

def run():
    messages = json.loads((ROOT/"data/messages.json").read_text(encoding="utf-8"))
    train = [r for r in messages if r["split"]=="train"]
    test = [r for r in messages if r["split"]=="test"]
    # Build from training only; a future unknown token must not silently refit vocabulary.
    vocabulary = sorted({t for r in train for t in tokens(r["text"])})
    trigger = {"refund","late","broken"}
    if not trigger <= set(vocabulary):
        raise ValueError("The supplied baseline triggers must have training support.")
    predictions = []
    for row in test:
        counts = Counter(tokens(row["text"]))
        pred = "review" if any(counts[t] for t in trigger) else "general"
        predictions.append({"id":row["id"],"text":row["text"],"actual":row["label"],
                            "predicted":pred,"unknown_tokens":sorted(set(counts)-set(vocabulary))})
    matrix = {name:0 for name in ["tp","fp","fn","tn"]}
    for row in predictions:
        actual, pred = row["actual"]=="review", row["predicted"]=="review"
        matrix["tp" if actual and pred else "fp" if pred else "fn" if actual else "tn"] += 1
    corpus = json.loads((ROOT/"data/corpus.json").read_text(encoding="utf-8"))
    queries = [("refund window","policy-current"),("shipping delivery","shipping-current"),("banana invoice",None)]
    results = [{"query":q,"expected":expected,"result":retrieve(q,corpus)} for q,expected in queries]
    return {"vocabulary":vocabulary,"test_predictions":predictions,"confusion":matrix,
            "accuracy":(matrix["tp"]+matrix["tn"])/len(test),"retrieval":results,
            "boundary":"Rule and lexical cosine baseline only. Sources are fictional; no semantic embeddings, generated answer, real support action or reliable policy interpretation."}

if __name__=="__main__":
    print(json.dumps(run(),indent=2))
