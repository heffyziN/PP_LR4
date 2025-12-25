import requests
import time
from typing import Optional, Dict, List


class CryptoAPI:
    def __init__(self):
        self.base_url = "https://api.coingecko.com/api/v3"

    def get_price(self, coin_id: str = 'bitcoin', vs_currency: str = 'usd') -> Optional[Dict]:
        """Получить текущую цену криптовалюты"""
        try:
            response = requests.get(
                f"{self.base_url}/simple/price",
                params={
                    'ids': coin_id,
                    'vs_currencies': vs_currency,
                    'include_24hr_change': 'true'
                },
                timeout=10
            )

            if response.status_code == 200:
                data = response.json()
                if coin_id in data:
                    return {
                        'price': data[coin_id].get(vs_currency, 0),
                        'change': data[coin_id].get(f'{vs_currency}_24h_change', 0)
                    }
            return None

        except Exception as e:
            print(f"API Error in get_price: {e}")
            return None

    def get_top_cryptos(self, limit: int = 10, vs_currency: str = 'usd') -> Optional[List[Dict]]:
        """Получить топ криптовалют по рыночной капитализации"""
        try:
            response = requests.get(
                f"{self.base_url}/coins/markets",
                params={
                    'vs_currency': vs_currency,
                    'order': 'market_cap_desc',
                    'per_page': limit,
                    'page': 1,
                    'sparkline': 'false'
                },
                timeout=10
            )

            if response.status_code == 200:
                coins = response.json()
                result = []
                for coin in coins:
                    result.append({
                        'id': coin.get('id', ''),
                        'symbol': coin.get('symbol', '').upper(),
                        'name': coin.get('name', ''),
                        'current_price': coin.get('current_price', 0),
                        'price_change_24h': coin.get('price_change_percentage_24h', 0)
                    })
                return result
            return None

        except Exception as e:
            print(f"API Error in get_top_cryptos: {e}")
            return None

    def get_historical_data(self, coin_id: str = 'bitcoin', days: int = 7, vs_currency: str = 'usd') -> Optional[
        List[Dict]]:
        """Получить исторические данные за период"""
        try:
            response = requests.get(
                f"{self.base_url}/coins/{coin_id}/market_chart",
                params={
                    'vs_currency': vs_currency,
                    'days': days
                },
                timeout=10
            )

            if response.status_code == 200:
                data = response.json()
                if 'prices' in data:
                    result = []
                    for price_data in data['prices'][:100]:  # Ограничиваем 100 точками
                        timestamp = price_data[0] / 1000
                        result.append({
                            'timestamp': timestamp,
                            'datetime': time.strftime('%Y-%m-%d %H:%M', time.localtime(timestamp)),
                            'price': price_data[1]
                        })
                    return result
            return None

        except Exception as e:
            print(f"API Error in get_historical_data: {e}")
            return None