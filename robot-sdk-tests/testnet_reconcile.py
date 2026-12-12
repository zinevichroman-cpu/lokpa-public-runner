"""Conservative reconciliation of a single spot IOC against status and fills."""
from decimal import Decimal as D

def reconcile_evidence(p, cloid, reply, fills):
    unresolved = {'status': 'UNRESOLVED'}
    try:
        if reply['status'] != 'order' or not isinstance(fills, list):
            return unresolved
        envelope = reply['order']; o = envelope['order']; state = envelope['status']
        side = 'B' if p['side'] == 'buy' else 'A'
        requested, remaining, limit = D(p['size']), D(o['sz']), D(p['price'])
        if (o['cloid'] != cloid or o['coin'] != p['coin'] or o['side'] != side
                or D(o['origSz']) != requested or D(o['limitPx']) != limit
                or not 0 <= remaining <= requested or o['tif'] != 'Ioc'):
            return unresolved
        oid = o['oid']
        if type(oid) is not int or oid < 0:
            return unresolved
        matched = [f for f in fills if f['oid'] == oid]
        total = D(0); notional = D(0); fees = {}; tids = set()
        for f in matched:
            qty, px, fee = D(f['sz']), D(f['px']), D(f['fee'])
            if (f['coin'] != p['coin'] or f['side'] != side or f['tid'] in tids
                    or not all(x.is_finite() for x in (qty, px, fee)) or qty <= 0 or px <= 0
                    or (side == 'B' and px > limit) or (side == 'A' and px < limit)):
                return unresolved
            tids.add(f['tid']); total += qty; notional += qty*px
            token = f['feeToken']; fees[token] = fees.get(token, D(0)) + fee
        if state == 'filled' and remaining == 0 and total == requested:
            result = 'FILLED_VERIFIED'
        elif state in ('canceled','selfTradeCanceled','scheduledCancel') and total == requested-remaining and remaining > 0:
            result = 'PARTIAL_VERIFIED' if total else 'CANCELED_VERIFIED'
        elif (state == 'rejected' or state.endswith('Rejected')) and remaining == requested and total == 0:
            result = 'REJECTED_VERIFIED'
        else:
            return unresolved
        return {'status':result, 'oid':oid, 'filled_size':str(total), 'notional':str(notional),
                'fees':{k:str(v) for k,v in fees.items()}, 'fills':matched}
    except (KeyError, TypeError, ValueError, ArithmeticError, AttributeError):
        return unresolved
