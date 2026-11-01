"""Disposable typed assistant simulation. No live API, mail, voice or credentials."""
from datetime import date
def receipt_total(amounts):
    total=0
    for amount in amounts:
        total=amount  # Deliberate learner bug: accumulation is missing.
    return total
def daily_brief(tasks,today):
    cutoff=date.fromisoformat(today)
    due=[]
    for task in tasks:
        if set(task)!={"title","due"} or not isinstance(task["title"],str):
            raise ValueError("Expected title and due fields.")
        when=date.fromisoformat(task["due"])
        if when<=cutoff:
            due.append(task["title"])
    return sorted(due)
def simulate_create(request,records):
    if set(request)!={"idempotency_key","title"}:
        return {"status":400,"error":"Unexpected fields"}
    key=request["idempotency_key"]
    if not isinstance(key,str) or not key or not isinstance(request["title"],str):
        return {"status":400,"error":"Invalid input"}
    if key in records:
        if records[key]["title"]!=request["title"]:
            return {"status":409,"error":"Key reused for a different request"}
        return {"status":200,"record":records[key],"replayed":True}
    records[key]={"id":len(records)+1,"title":request["title"]}
    return {"status":201,"record":records[key],"replayed":False}
def run():
    print("receipt_bug",receipt_total([2,3,4]),"expected",9)
    tasks=[{"title":"Prepare brief","due":"2026-01-02"},{"title":"Future task","due":"2026-01-04"}]
    print("daily_brief",daily_brief(tasks,"2026-01-03"))
    records={}
    request={"idempotency_key":"practice-1","title":"Draft only"}
    first=simulate_create(request,records)
    replay=simulate_create(request,records)
    conflict=simulate_create({**request,"title":"Different"},records)
    print("request_statuses",first["status"],replay["status"],conflict["status"],"records",len(records))
if __name__=="__main__":
    run()
