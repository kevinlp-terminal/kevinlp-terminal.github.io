import json,urllib.request,urllib.parse
def g(u):
    return json.load(urllib.request.urlopen(u,timeout=120))
def q(host,ds,ext='json',**p):
    return g(f"https://{host}/resource/{ds}.{ext}?"+urllib.parse.urlencode({'$'+k:v for k,v in p.items()}))
out={}
out['mta']=q('data.ny.gov','39hk-dx4f',limit=1000)
print('mta',len(out['mta']),out['mta'][0])
W="ky_cd in(105,106,109,344) and station_name is not null and station_name!='(null)'"
out['pts']=q('data.cityofnewyork.us','5uac-w243',select='station_name,boro_nm,latitude,longitude,count(*) as n',where=W,group='station_name,boro_nm,latitude,longitude',limit=20000)
print('pts',len(out['pts']),out['pts'][:3])
for ds in ('s692-irgq',):
    try:
        l=q('data.ny.gov',ds,'geojson',limit=2000);out['lines']=l;print('lines',len(l['features']),l['features'][0]['properties'],l['features'][0]['geometry']['type'])
    except Exception as e:print('lines',ds,e)
out['pct']=q('data.cityofnewyork.us','5uac-w243',select='addr_pct_cd,avg(latitude) as la,avg(longitude) as lo',group='addr_pct_cd',limit=200)
json.dump(out,open('places.json','w'),separators=(',',':'))
