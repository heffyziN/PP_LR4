import sqlite3


class Database:
    def __init__(self, db_path: str = 'crypto_bot.db'):
        self.db_path = db_path
        self._init_db()

    def _init_db(self):
        """Инициализация базы данных"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Таблица избранных криптовалют
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS favorites (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                coin_id TEXT,
                coin_name TEXT
            )
        ''')

        conn.commit()
        conn.close()

    def add_favorite(self, user_id: int, coin_id: str, coin_name: str):
        """Добавление криптовалюты в избранное"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            # Проверяем, не добавлена ли уже
            cursor.execute('''
                SELECT id FROM favorites 
                WHERE user_id = ? AND coin_id = ?
            ''', (user_id, coin_id))

            if cursor.fetchone() is None:
                cursor.execute('''
                    INSERT INTO favorites (user_id, coin_id, coin_name)
                    VALUES (?, ?, ?)
                ''', (user_id, coin_id, coin_name))

            conn.commit()
            conn.close()
            return True
        except Exception as e:
            print(f"Ошибка добавления в избранное: {e}")
            return False

    def get_favorites(self, user_id: int):
        """Получение списка избранных криптовалют"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            cursor.execute('''
                SELECT coin_id, coin_name 
                FROM favorites 
                WHERE user_id = ?
            ''', (user_id,))

            favorites = []
            for row in cursor.fetchall():
                favorites.append({
                    'coin_id': row[0],
                    'coin_name': row[1]
                })

            conn.close()
            return favorites
        except Exception as e:
            print(f"Ошибка получения избранного: {e}")
            return []

    def remove_favorite(self, user_id: int, coin_id: str):
        """Удаление криптовалюты из избранного"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()

            cursor.execute('''
                DELETE FROM favorites 
                WHERE user_id = ? AND coin_id = ?
            ''', (user_id, coin_id))

            conn.commit()
            conn.close()
            return True
        except Exception as e:
            print(f"Ошибка удаления из избранного: {e}")
            return False