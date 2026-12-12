import json,time,urllib.request
from pathlib import Path
DAY=86400000
def read(p):
    req=urllib.request.Request('https://api.hyperliquid.xyz/info',data=json.dumps(p).encode(),headers={'Content-Type':'application/json'})
    with urllib.request.urlopen(req,timeout=20) as r:return json.load(r)
meta=read({'type':'spotMeta'})
tokens={x['index']:x['name'] for x in meta['tokens']}
matches=[p for p in meta['universe'] if [tokens[i] for i in p['tokens']]==['UBTC','USDC']]
assert len(matches)==1
pair=matches[0];coin=pair['name'];now=int(time.time()*1000);day=now//DAY*DAY
candles=read({'type':'candleSnapshot','req':{'coin':coin,'interval':'1d','startTime':day-220*DAY,'endTime':now}})
book=read({'type':'l2Book','coin':coin})
closed=sorted([r for r in candles if int(r['T'])<day],key=lambda r:int(r['t']))
assert len(closed)>=201 and int(closed[-1]['t'])==day-DAY
assert all(int(b['t'])-int(a['t'])==DAY for a,b in zip(closed,closed[1:]))
assert abs(now-int(book['time']))<=120000
bid=float(book['levels'][0][0]['px']);ask=float(book['levels'][1][0]['px'])
assert 0<bid<=ask
snapshot={'now':now,'spotMeta':{'tokens':[x for x in meta['tokens'] if x['index'] in pair['tokens']],'universe':[pair]},'candleSnapshot':candles,'l2Book':book}
Path('market_snapshot.json').write_text(json.dumps(snapshot),encoding='utf-8')
print('PUBLIC_READ_ONLY',coin,'timestamp_ms',now,'closed_days',len(closed),'bid',bid,'ask',ask)
print('NO ACCOUNT CREDENTIALS, NO ORDERS')
