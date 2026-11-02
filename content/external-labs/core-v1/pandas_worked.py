"""Optional external route. Install pandas only in your own chosen environment."""
from pathlib import Path
import pandas as pd

ROOT=Path(__file__).resolve().parent
def run():
    raw=pd.read_csv(ROOT/"starter_sales.csv",dtype={"order_id":"string"})
    sales=raw.copy()
    sales["order_date"]=pd.to_datetime(sales["order_date"],errors="coerce")
    sales["revenue"]=pd.to_numeric(sales["revenue"],errors="coerce")
    assert len(sales)==6 and sales["order_id"].is_unique
    assert sales[["order_date","revenue"]].notna().all().all()
    summary=sales.groupby("region",dropna=False)[["revenue","units"]].sum()
    summary["revenue_per_unit"]=summary["revenue"]/summary["units"]
    office=sales.loc[sales["category"]=="Office"]
    return summary, {"rows":len(office),"units":int(office["units"].sum()),"revenue":float(office["revenue"].sum())}
if __name__=="__main__":
    summary,office=run()
    print(summary)
    print("Office",office)
