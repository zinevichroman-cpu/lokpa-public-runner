"""Hyperliquid SDK transport restricted to Testnet and spot IOC orders."""
import re
from decimal import Decimal

URL = 'https://api.hyperliquid-testnet.xyz'

def sdk_sender(address, key, exchange_factory=None):
    from eth_account import Account
    from hyperliquid.exchange import Exchange
    from hyperliquid.utils.types import Cloid
    if not re.fullmatch(r'0x[0-9a-fA-F]{40}', address):
        raise ValueError('Invalid public account address')
    agent = Account.from_key(key)
    if agent.address.lower() == address.lower():
        raise ValueError('Use a separate TESTNET agent, not the main wallet key')
    exchange = (exchange_factory or Exchange)(agent, URL, account_address=address, timeout=15)
    def send(p, cloid):
        if p['address'].lower() != address.lower() or not re.fullmatch(r'@\d+', p['coin']):
            raise ValueError('Account or spot asset mismatch')
        if p['side'] not in ('buy', 'sell'):
            raise ValueError('Invalid side')
        size, price = Decimal(p['size']), Decimal(p['price'])
        if not (size.is_finite() and price.is_finite() and size > 0 and price > 0 and 10 <= size*price <= 15):
            raise ValueError('Invalid test notional')
        return exchange.order(p['coin'], p['side']=='buy', float(size), float(price), {'limit': {'tif': 'Ioc'}}, cloid=Cloid.from_str(cloid))
    return send
