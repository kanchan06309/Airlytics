from fastapi import APIRouter, Query
from app.database import connect
router=APIRouter(prefix='/flights',tags=['Fare observations'])
@router.get('')
def list_flights(origin:str|None=Query(default=None),destination:str|None=Query(default=None)):
    sql='SELECT * FROM fare_observations WHERE 1=1'; params=[]
    if origin: sql+=' AND origin=?'; params.append(origin.upper())
    if destination: sql+=' AND destination=?'; params.append(destination.upper())
    sql+=' ORDER BY observed_at DESC LIMIT 1000'
    with connect() as con: rows=con.execute(sql,params).fetchall()
    result=[]
    for row in rows:
        item=dict(row); item['date']=(item.get('departure_at') or item.get('observed_at') or '')[:10]; result.append(item)
    return result
