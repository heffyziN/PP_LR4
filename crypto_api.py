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