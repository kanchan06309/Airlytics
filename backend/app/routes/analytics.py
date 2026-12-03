from collections import defaultdict
from statistics import mean
from fastapi import APIRouter, HTTPException, UploadFile, File
import csv, io
from app.database import connect
from app.routes.live_flights import AIRPORTS
router=APIRouter(prefix='/analytics',tags=['Analytics'])

@router.get('/overview')
def overview():
    with connect() as con:
        rows=con.execute('SELECT * FROM fare_observations ORDER BY observed_at DESC').fetchall()
    records=[dict(r) for r in rows]
    if not records:
        return {'total_observations':0,'average_fare':0,'lowest_fare':0,'highest_fare':0,'airline_count':0,'route_count':0,'trend':[],'top_routes':[],'data_status':'No live observations collected yet.'}
    prices=[r['price'] for r in records]; by_date=defaultdict(list); routes=defaultdict(int)
    for r in records:
        by_date[(r['observed_at'] or '')[:10]].append(r['price']); routes[f"{r['origin']} → {r['destination']}"]+=1
    return {'total_observations':len(records),'average_fare':round(mean(prices),2),'lowest_fare':min(prices),'highest_fare':max(prices),'airline_count':len({r['airline'] for r in records}),'route_count':len(routes),'trend':[{'date':d,'average':round(mean(v),2)} for d,v in sorted(by_date.items())],'top_routes':[{'route':k,'count':v} for k,v in sorted(routes.items(),key=lambda x:x[1],reverse=True)[:8]],'data_status':'Provider observations saved by Airlytics.'}

@router.get('/map')
def map_data():
    with connect() as con:
        rows=con.execute('''SELECT origin,destination,COUNT(*) observations,AVG(price) average_fare,MIN(price) lowest_fare,MAX(observed_at) last_observed FROM fare_observations GROUP BY origin,destination''').fetchall()
    airport_by_code={a['code']:a for a in AIRPORTS}
    routes=[]
    for row in rows:
        r=dict(row)
        if r['origin'] in airport_by_code and r['destination'] in airport_by_code:
            routes.append({**r,'from':airport_by_code[r['origin']],'to':airport_by_code[r['destination']]})
    return {'airports':AIRPORTS,'routes':routes,'notice':'Map contains routes for which Airlytics has stored provider observations.'}

@router.post('/import-cpi-csv')
async def import_cpi_csv(file:UploadFile=File(...)):
    """Import original MoSPI exports or normalized Airlytics CPI CSVs.

    Original MoSPI exports do not include expenditure weights. Such weights are
    stored as 0 (unknown), never fabricated, and cannot be used for contribution.
    """
    if not file.filename.lower().endswith('.csv'):
        raise HTTPException(400,'Upload a CSV file.')
    try:
        content=(await file.read()).decode('utf-8-sig')
        reader=csv.DictReader(io.StringIO(content))
        if not reader.fieldnames:
            raise ValueError('CSV has no header row.')
        fields={f.strip().lower() for f in reader.fieldnames}
        original_required={'year','month','state','sector','item','code','index'}
        normalized_required={'month','sector','item_code','item_name','index_value'}
        is_mospi=original_required.issubset(fields)
        if not is_mospi and not normalized_required.issubset(fields):
            raise ValueError('Expected original MoSPI columns or normalized Airlytics CPI columns.')
        inserted=0
        from datetime import datetime
        with connect() as con:
            for raw in reader:
                row={(k or '').strip().lower():(v.strip() if isinstance(v,str) else v) for k,v in raw.items()}
                if is_mospi:
                    year=int(row['year'])
                    month_num=datetime.strptime(row['month'].title(),'%B').month
                    month=f'{year:04d}-{month_num:02d}'
                    sector=row.get('sector','').lower()
                    code=row['code']; name=row['item']
                    index_value=float(row['index'])
                    weight=0.0
                    inflation=float(row['inflation']) if row.get('inflation') not in (None,'','-') else None
                    base_year=int(row['base_year']) if row.get('base_year') else None
                    series=row.get('series'); state=row.get('state'); division=row.get('division')
                    item_group=row.get('group'); item_class=row.get('class')
                    sub_class=row.get('sub_class'); imputation=row.get('imputation')
                else:
                    month=row['month']; sector=row['sector'].lower()
                    code=row['item_code']; name=row['item_name']
                    index_value=float(row['index_value'])
                    weight=float(row.get('weight_pct') or 0)
                    inflation=float(row['inflation_pct']) if row.get('inflation_pct') not in (None,'','-') else None
                    base_year=int(row['base_year']) if row.get('base_year') else None
                    series=row.get('series'); state=row.get('state'); division=row.get('division')
                    item_group=row.get('group'); item_class=row.get('class')
                    sub_class=row.get('sub_class'); imputation=row.get('imputation')
                if len(month)!=7 or not code or not name or index_value<=0 or weight<0:
                    raise ValueError(f'Invalid month, item, index or weight in row: {raw}')
                con.execute("""INSERT INTO cpi_observations
                    (month,sector,item_code,item_name,index_value,weight_pct,inflation_pct,base_year,series,state,division,item_group,item_class,sub_class,imputation)
                    VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                    ON CONFLICT(month,sector,item_code) DO UPDATE SET
                    item_name=excluded.item_name,index_value=excluded.index_value,weight_pct=excluded.weight_pct,
                    inflation_pct=excluded.inflation_pct,base_year=excluded.base_year,series=excluded.series,
                    state=excluded.state,division=excluded.division,item_group=excluded.item_group,
                    item_class=excluded.item_class,sub_class=excluded.sub_class,imputation=excluded.imputation""",
                    (month,sector,code,name,index_value,weight,inflation,base_year,series,state,division,item_group,item_class,sub_class,imputation))
                inserted+=1
        return {'imported_rows':inserted,'format':'original_mospi' if is_mospi else 'airlytics_normalized',
                'series':'MoSPI CPI 2024=100','weight_status':'not supplied; stored as unknown (0)' if is_mospi else 'weight imported when supplied',
                'message':'CPI observations imported. Add the separately published official expenditure weight before estimating CPI contribution.'}
    except (ValueError,KeyError,UnicodeDecodeError) as exc:
        raise HTTPException(400,f'Invalid CPI CSV: {exc}')


@router.post('/import-route-weights-csv')
async def import_route_weights_csv(file:UploadFile=File(...)):
    """Import an Airlytics route sampling weight file: origin,destination,weight_pct.
    These weights must be documented and are not automatically MoSPI CPI weights.
    """
    if not file.filename.lower().endswith('.csv'): raise HTTPException(400,'Upload a CSV file.')
    reader=csv.DictReader(io.StringIO((await file.read()).decode('utf-8-sig')))
    required={'origin','destination','weight_pct'}
    if not reader.fieldnames or not required.issubset(set(reader.fieldnames)): raise HTTPException(400,'Required CSV columns: origin,destination,weight_pct')
    count=0
    try:
        with connect() as con:
            for row in reader:
                origin=row['origin'].strip().upper(); destination=row['destination'].strip().upper(); weight=float(row['weight_pct'])
                if len(origin)!=3 or len(destination)!=3 or origin==destination or weight<=0: raise ValueError('Invalid route or weight.')
                con.execute('INSERT INTO route_weights(origin,destination,weight_pct) VALUES(?,?,?) ON CONFLICT(origin,destination) DO UPDATE SET weight_pct=excluded.weight_pct',(origin,destination,weight)); count+=1
    except (ValueError,KeyError) as exc: raise HTTPException(400,f'Invalid CSV row: {exc}')
    return {'imported_rows':count,'message':'Route weights imported. Document their sampling basis; these are Airlytics route weights, not CPI basket weights.'}

@router.get('/cpi')
def cpi_summary(sector:str='combined'):
    with connect() as con:
        rows=con.execute('SELECT * FROM cpi_observations WHERE sector=? ORDER BY month,item_code',(sector.lower(),)).fetchall()
    if not rows: return {'available':False,'message':'No official CPI observations imported. Import MoSPI monthly item-level CPI data and official item weights using /api/analytics/import-cpi-csv.','base':'2024=100'}
    grouped=defaultdict(list)
    for row in rows: grouped[row['item_code']].append(dict(row))
    latest=max(r['month'] for r in rows)
    latest_rows=[dict(r) for r in rows if r['month']==latest]
    return {'available':True,'base':'2024=100','sector':sector,'latest_month':latest,'items':latest_rows,'months':sorted({r['month'] for r in rows})}

@router.get('/price-index')
def price_index():
    with connect() as con:
        rows=con.execute('SELECT * FROM fare_observations ORDER BY observed_at').fetchall()
        weights=con.execute('SELECT * FROM route_weights').fetchall()
    records=[dict(r) for r in rows]
    if not records: return {'available':False,'airfare_price_index':None,'data_status':'No live fares stored yet. Search a route using the live fare search first.'}
    by_route=defaultdict(list)
    for r in records:
        month=(r['departure_at'] or r['observed_at'] or '')[:7]
        by_route[(r['origin'],r['destination'])].append((month,float(r['price'])))
    route_weights={(r['origin'],r['destination']):float(r['weight_pct']) for r in weights}
    route_rows=[]; weighted=0; weight_total=0
    for (origin,destination),observations in by_route.items():
        months=sorted({m for m,_ in observations if m})
        if len(months)<2: continue
        base_month=months[0]; current_month=months[-1]
        base=[p for m,p in observations if m==base_month]; current=[p for m,p in observations if m==current_month]
        if not base or not current: continue
        base_avg=mean(base); current_avg=mean(current); idx=current_avg/base_avg*100
        w=route_weights.get((origin,destination),1.0)
        weighted+=idx*w; weight_total+=w
        route_rows.append({'route':f'{origin} → {destination}','origin':origin,'destination':destination,'base_month':base_month,'current_month':current_month,'base_fare':round(base_avg,2),'current_average_fare':round(current_avg,2),'route_index':round(idx,2),'weight_pct':w,'change_pct':round(idx-100,2),'base_observations':len(base),'current_observations':len(current)})
    if not route_rows:
        return {'available':False,'airfare_price_index':None,'data_status':'Need observations from at least two distinct travel months per route. Collect fares regularly before calculating a time comparison.','routes':[]}
    overall=weighted/weight_total
    cpi_component=None
    with connect() as con:
        cpi_rows=con.execute("SELECT * FROM cpi_observations WHERE lower(item_name) LIKE '%airfare%' OR lower(item_name) LIKE '%air fare%' OR lower(item_name) LIKE '%air passenger transport%' ORDER BY month").fetchall()
    if cpi_rows:
        cpi_months=sorted({r['month'] for r in cpi_rows})
        if len(cpi_months)>=2:
            prev,latest=cpi_months[-2],cpi_months[-1]
            previous=[dict(r) for r in cpi_rows if r['month']==prev]
            current=[dict(r) for r in cpi_rows if r['month']==latest]
            if previous and current and mean([r['weight_pct'] for r in current]) > 0:
                b=mean([r['index_value'] for r in previous]); c=mean([r['index_value'] for r in current]); weight=mean([r['weight_pct'] for r in current]); inflation=(c/b-1)*100
                cpi_component={'item_name':current[0]['item_name'],'previous_month':prev,'current_month':latest,'previous_index':round(b,2),'current_index':round(c,2),'official_weight_pct':round(weight,4),'estimated_contribution_pp':round(weight*inflation/100,4),'item_inflation_pct':round(inflation,2),'source':'Imported MoSPI CPI 2024=100 CSV'}
    return {'available':True,'base_period':'First stored departure month per route','current_period':'Latest stored departure month per route','airfare_price_index':round(overall,2),'base_index':100,'change_pct':round(overall-100,2),'routes':route_rows,'weight_method':'Imported route weights when available; equal route weights otherwise.','cpi_component':cpi_component,'estimated_cpi_contribution_pp':cpi_component['estimated_contribution_pp'] if cpi_component else None,'cpi_airfare_weight_pct':cpi_component['official_weight_pct'] if cpi_component else None,'data_status':'Experimental Airlytics index based on stored provider fare quotes. Not an official MoSPI index. CPI contribution is estimated only when an airfare CPI item and official item weight have been imported. Do not report this as official CPI.'}
