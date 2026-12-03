import os
from datetime import datetime, timezone
from typing import Optional
import requests
from fastapi import APIRouter, HTTPException, Query
from app.database import connect

router = APIRouter(prefix='/live-flights', tags=['Live flight data'])
AIRPORTS = [
 {'code':'DEL','city':'Delhi','name':'Indira Gandhi International','lat':28.5562,'lng':77.1000},
 {'code':'BOM','city':'Mumbai','name':'Chhatrapati Shivaji Maharaj International','lat':19.0896,'lng':72.8656},
 {'code':'BLR','city':'Bengaluru','name':'Kempegowda International','lat':13.1986,'lng':77.7066},
 {'code':'MAA','city':'Chennai','name':'Chennai International','lat':12.9941,'lng':80.1709},
 {'code':'HYD','city':'Hyderabad','name':'Rajiv Gandhi International','lat':17.2403,'lng':78.4294},
 {'code':'CCU','city':'Kolkata','name':'Netaji Subhas Chandra Bose International','lat':22.6547,'lng':88.4467},
 {'code':'COK','city':'Kochi','name':'Cochin International','lat':10.1520,'lng':76.4019},
 {'code':'GOI','city':'Goa','name':'Manohar International','lat':15.3808,'lng':73.8314},
 {'code':'PNQ','city':'Pune','name':'Pune Airport','lat':18.5822,'lng':73.9197},
 {'code':'AMD','city':'Ahmedabad','name':'Sardar Vallabhbhai Patel International','lat':23.0772,'lng':72.6347},
 {'code':'JAI','city':'Jaipur','name':'Jaipur International','lat':26.8242,'lng':75.8122},
 {'code':'LKO','city':'Lucknow','name':'Chaudhary Charan Singh International','lat':26.7606,'lng':80.8893},
]


def _provider_error(response, provider):
    try:
        payload=response.json()
        detail=payload.get('error',{}).get('message') or payload.get('message') or str(payload)
    except Exception:
        detail=response.text[:500]
    raise HTTPException(response.status_code if response.status_code < 500 else 502,
                        f'{provider} request failed ({response.status_code}): {detail}')

@router.get('/airports')
def airports():
    return AIRPORTS

def _duration_text(minutes):
    if minutes is None: return None
    try: return f"{int(minutes)//60}h {int(minutes)%60}m"
    except (TypeError, ValueError): return str(minutes)

@router.get('/search')
def search(origin:str=Query(min_length=3,max_length=3),
           destination:str=Query(min_length=3,max_length=3),
           departure_date:str=Query(),
           adults:int=Query(default=1,ge=1,le=9),
           currency:str='INR',
           max_results:int=Query(default=30,ge=1,le=100)):
    """Search fares through Ignav and persist each returned quote."""
    try: datetime.strptime(departure_date,'%Y-%m-%d')
    except ValueError: raise HTTPException(422,'departure_date must be YYYY-MM-DD')
    origin, destination = origin.upper(), destination.upper()
    if origin == destination: raise HTTPException(422,'Origin and destination must be different.')
    api_key=os.getenv('IGNAV_API_KEY')
    if not api_key:
        raise HTTPException(503,'Ignav API key missing. Add IGNAV_API_KEY to backend/.env.')
    try:
        response=requests.post('https://ignav.com/api/fares/one-way',
            headers={'X-Api-Key':api_key,'Content-Type':'application/json'},
            json={'origin':origin,'destination':destination,'departure_date':departure_date,
                  'adults':adults,'market':'IN'},
            timeout=40)
        if not response.ok: _provider_error(response,'Ignav')
        payload=response.json()
    except requests.RequestException as exc:
        raise HTTPException(502,f'Ignav connection failed: {exc}')
    results=[]
    observed_at=payload.get('observed_at') or datetime.now(timezone.utc).isoformat()
    with connect() as con:
        for offer in payload.get('itineraries',[])[:max_results]:
            leg=offer.get('outbound') or {}
            segments=leg.get('segments') or []
            first=segments[0] if segments else {}
            last=segments[-1] if segments else {}
            price_obj=offer.get('price') or {}
            amount=price_obj.get('amount')
            if amount is None: continue
            currency_code=price_obj.get('currency') or currency.upper()
            airline=leg.get('carrier') or first.get('operating_carrier_name') or first.get('marketing_carrier_code') or 'Unknown airline'
            flight_no=first.get('flight_number')
            departure_at=first.get('departure_time_utc') or first.get('departure_time_local') or f'{departure_date}T00:00:00'
            arrival_at=last.get('arrival_time_utc') or last.get('arrival_time_local')
            duration=leg.get('duration_minutes') or (first.get('duration_minutes') if first else None)
            stops=max(0,len(segments)-1)
            item={'id':offer.get('ignav_id'),'origin':origin,'destination':destination,
                  'airline':airline,'airline_code':first.get('marketing_carrier_code'),
                  'flight_number':flight_no,'departure_at':departure_at,'arrival_at':arrival_at,
                  'price':float(amount),'currency':currency_code,'duration':_duration_text(duration),
                  'duration_minutes':duration,'stops':stops,'source':'Ignav',
                  'observed_at':observed_at,'price_status':price_obj.get('status')}
            results.append(item)
            con.execute("INSERT INTO fare_observations(source,origin,destination,airline,flight_number,departure_at,observed_at,price,currency,duration,stops,raw_offer_id) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                ('Ignav',origin,destination,airline,flight_no,departure_at,observed_at,float(amount),currency_code,item['duration'],stops,str(offer.get('ignav_id') or '')))
    results.sort(key=lambda x:x['price'])
    return {'source':'Ignav','environment':'production API','is_live_environment':True,
            'origin':origin,'destination':destination,'departure_date':departure_date,
            'count':len(results),'offers':results,
            'notice':'Fare quotes retrieved from Ignav. Quotes may be reused for up to 30 minutes and are not guaranteed until confirmed with the booking provider.'}

@router.get('/aviationstack')
def aviationstack_flights(dep_iata:Optional[str]=None, arr_iata:Optional[str]=None,
                          limit:int=Query(default=100,ge=1,le=100)):
    """Fetch current flight records from Aviationstack; aircraft positions are present only when supplied by provider."""
    key=os.getenv('AVIATIONSTACK_API_KEY')
    if not key:
        raise HTTPException(503,'Aviationstack API key missing. Add AVIATIONSTACK_API_KEY to backend/.env.')
    params={'access_key':key,'limit':limit}
    if dep_iata: params['dep_iata']=dep_iata.upper()
    if arr_iata: params['arr_iata']=arr_iata.upper()
    try:
        response=requests.get('https://api.aviationstack.com/v1/flights',params=params,timeout=30)
        if not response.ok: _provider_error(response,'Aviationstack')
        payload=response.json()
        if payload.get('error'):
            raise HTTPException(502, f"Aviationstack API error: {payload.get('error')}")
    except requests.RequestException as exc:
        raise HTTPException(502,f'Aviationstack connection failed: {exc}')
    flights=[]
    for f in payload.get('data',[]):
        live=f.get('live') or {}
        dep=f.get('departure') or {}; arr=f.get('arrival') or {}
        flights.append({
            'flight_number':(f.get('flight') or {}).get('iata') or (f.get('flight') or {}).get('number'),
            'airline':(f.get('airline') or {}).get('name') or 'Unknown airline',
            'status':f.get('flight_status') or 'unknown',
            'origin':dep.get('iata'),'destination':arr.get('iata'),
            'departure_at':dep.get('scheduled') or dep.get('estimated'),
            'arrival_at':arr.get('scheduled') or arr.get('estimated'),
            'latitude':live.get('latitude'),'longitude':live.get('longitude'),
            'altitude':live.get('altitude'),'speed':live.get('speed_horizontal'),
            'direction':live.get('direction'),'updated_at':live.get('updated')
        })
    return {'source':'Aviationstack','count':len(flights),'flights':flights,
            'pagination':payload.get('pagination'),
            'notice':'Aircraft coordinates are shown only when Aviationstack returns live latitude/longitude for a flight. Free-plan endpoint coverage and fields depend on your subscription.'}

@router.get('/observations')
def observations(limit:int=Query(default=500,ge=1,le=5000)):
    with connect() as con:
        rows=con.execute('SELECT * FROM fare_observations ORDER BY observed_at DESC LIMIT ?', (limit,)).fetchall()
    return [dict(r) for r in rows]
