import time


class CryptoAPI:
    def __init__(self):
        self.base_url = "https://api.coingecko.com/api/v3"

    def get_price(self, coin_id: str, currency: str = 'usd'):
        """Получить текущую цену криптовалюты"""
        try:
            response = requests.get(
                f"{self.base_url}/simple/price",
                params={
                    'ids': coin_id,
                    'vs_currencies': currency,
                    'include_24hr_change': 'true'
                },
                timeout=10
            )

            if response.status_code == 200:
                data = response.json()
                if coin_id in data:
                    return {
                        'price': data[coin_id].get(currency, 0),
                        'change': data[coin_id].get(f'{currency}_24h_change', 0)
                    }
            return None

        except Exception as e:
            print(f"API Error: {e}")
            return None

    def get_top_cryptos(self, limit: int = 10):
        """Получить топ криптовалют по капитализации"""
        try:
            response = requests.get(
                f"{self.base_url}/coins/markets",
                params={
                    'vs_currency': 'usd',
                    'order': 'market_cap_desc',
                    'per_page': limit,
                    'page': 1
                },
                timeout=10
            )

            if response.status_code == 200:
                coins = response.json()
                result = []
                for coin in coins:
                    result.append({
                        'name': coin.get('name', ''),
                        'symbol': coin.get('symbol', '').upper(),
                        'current_price': coin.get('current_price', 0),
                        'price_change_24h': coin.get('price_change_percentage_24h', 0)
                    })
                return result
            return None

        except Exception as e:
            print(f"API Error: {e}")
            return None

    def get_historical_data(self, coin_id: str, days: int = 7):
        """Получить исторические данные за период"""
        try:
            response = requests.get(
                f"{self.base_url}/coins/{coin_id}/market_chart",
                params={
                    'vs_currency': 'usd',
                    'days': days
                },
                timeout=10
            )

            if response.status_code == 200:
                data = response.json()
                if 'prices' in data:
                    result = []
                    for price_data in data['prices'][:100]:  # Ограничиваем 100 точками
                        result.append({
                            'timestamp': price_data[0] / 1000,
                            'datetime': time.strftime('%Y-%m-%d', time.localtime(price_data[0] / 1000)),
                            'price': price_data[1]
                        })
                    return result
            return None

        except Exception as e:
            print(f"API Error: {e}")
            return None