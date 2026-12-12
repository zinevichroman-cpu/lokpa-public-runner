"""Windows integration tests: official SDK, synthetic responses, no user credentials."""
import json, uuid, importlib.metadata
from decimal import Decimal as D, ROUND_DOWN
from unittest.mock import Mock
from eth_account import Account
from hyperliquid.exchange import Exchange
from sdk_transport import sdk_sender, URL
from testnet_reconcile import reconcile_evidence

assert URL == 'https://api.hyperliquid-testnet.xyz'
assert importlib.metadata.version('hyperliquid-python-sdk') == '0.24.1'
master, agent = Account.create(), Account.create()
cloid = '0x' + uuid.uuid4().hex
captured = []
def factory(*args, **kwargs):
    e = Exchange(*args, **kwargs)
    assert e.base_url == URL
    captured.append(e)
    return e
send = sdk_sender(master.address, agent.key, factory)
exchange = captured[0]
meta = exchange.info.spot_meta()
tokens = {t['index']:t for t in meta['tokens']}
pair = next(p for p in meta['universe'] if p['name']=='@460' and [tokens[i]['name'] for i in p['tokens']]==['IBTC','USDC'])
coin = pair['name']
book = exchange.info.l2_snapshot(coin)
price = D(book['levels'][1][0]['px'])
size = (D('12')/price).quantize(D(1).scaleb(-tokens[pair['tokens'][0]]['szDecimals']),rounding=ROUND_DOWN)
p = dict(address=master.address, coin=coin, side='buy', size=str(size), price=str(price))
ok={'status':'ok','response':{'type':'order','data':{'statuses':[{'filled':{'totalSz':str(size),'avgPx':str(price),'oid':123}}]}}}
original_post=exchange.post
exchange.post=Mock(return_value=ok)
assert send(p,cloid)==ok
path,payload=exchange.post.call_args.args
assert path=='/exchange'
wire=payload['action']['orders'][0]
assert wire['a']==10460 and wire['b'] is True and wire['t']=={'limit':{'tif':'Ioc'}} and wire['c']==cloid
assert D(wire['s'])==size and D(wire['p'])==price
assert all(k in payload['signature'] for k in ('r','s','v'))
print('SDK_TRANSPORT_SIGNED_IOC_MOCK_HTTP_PASS')
exchange.post.return_value={'status':'ok','response':{'data':{'statuses':[{'error':'synthetic rejection'}]}}}
assert 'error' in send(p,cloid)['response']['data']['statuses'][0]
print('SDK_TRANSPORT_REJECTION_FIXTURE_PASS')
order={'coin':coin,'side':'B','limitPx':str(price),'origSz':str(size),'sz':'0','oid':123,'tif':'Ioc','cloid':cloid}
reply={'status':'order','order':{'order':order,'status':'filled'}}
fill={'coin':coin,'side':'B','oid':123,'tid':1,'sz':str(size),'px':str(price),'fee':'0.01','feeToken':'USDC'}
assert reconcile_evidence(p,cloid,reply,[fill])['status']=='FILLED_VERIFIED'
assert reconcile_evidence(p,cloid,reply,[])['status']=='UNRESOLVED'
assert reconcile_evidence(p,cloid,reply,[fill,fill])['status']=='UNRESOLVED'
print('RECONCILIATION_FIXTURE_PASS')
# Real testnet rejection probe, no funded account, no user's wallet, one request only.
exchange.post=original_post
balance=exchange.info.spot_user_state(master.address)
assert isinstance(balance.get('balances'),list)
assert all(D(b['total'])==0 for b in balance['balances'])
print('FRESH_TESTNET_ACCOUNT_ZERO_SPOT_BALANCE')
try:
    reply=send(p,'0x'+uuid.uuid4().hex)
except Exception as e:
    print('TESTNET_SUBMISSION_UNCONFIRMED',type(e).__name__)
    raise
print('TESTNET_EXCHANGE_REPLY',json.dumps(reply))
rejected=reply.get('status')=='err' or any(isinstance(s,dict) and 'error' in s for s in reply.get('response',{}).get('data',{}).get('statuses',[])) if isinstance(reply.get('response'),dict) else reply.get('status')=='err'
assert rejected, 'Expected rejection from unfunded, unregistered testnet agent'
print('TESTNET_EXCHANGE_REJECTION_CONFIRMED; NO FILLED ORDER TEST')
