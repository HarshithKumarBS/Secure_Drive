import sqlite3
from datetime import datetime

class Database:
    def __init__(self, db_name="secure_army_chat_v2.db"):
        self.connection = sqlite3.connect(db_name, check_same_thread=False)
        self.cursor = self.connection.cursor()
        self.create_tables()

    def create_tables(self):
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash BLOB NOT NULL
            )
        ''')
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                sender_id INTEGER,
                receiver_id INTEGER,
                encrypted_message BLOB,
                key BLOB,
                timestamp TEXT
            )
        ''')
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS documents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                uploader_id INTEGER,
                doc_name TEXT,
                encrypted_file BLOB,
                key BLOB,
                upload_time TEXT
            )
        ''')
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS sos_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                latitude REAL,
                longitude REAL,
                timestamp TEXT
            )
        ''')
        self.connection.commit()

    def register_user(self, username, password_hash):
        try:
            self.cursor.execute('INSERT INTO users (username, password_hash) VALUES (?, ?)', (username, password_hash))
            self.connection.commit()
            return True
        except sqlite3.IntegrityError:
            return False

    def get_user(self, username):
        self.cursor.execute('SELECT * FROM users WHERE username = ?', (username,))
        return self.cursor.fetchone()

    def save_message(self, sender_id, receiver_id, encrypted_message, key):
        self.cursor.execute(
            'INSERT INTO messages (sender_id, receiver_id, encrypted_message, key, timestamp) VALUES (?, ?, ?, ?, ?)',
            (sender_id, receiver_id, encrypted_message, key, datetime.now().isoformat()))
        self.connection.commit()

    def get_messages(self, user1, user2):
        self.cursor.execute(
            '''SELECT sender_id, receiver_id, encrypted_message, key, timestamp FROM messages
               WHERE (sender_id=? AND receiver_id=?) OR (sender_id=? AND receiver_id=?)
               ORDER BY timestamp ASC''', (user1, user2, user2, user1))
        return self.cursor.fetchall()

    def log_sos(self, user_id, latitude, longitude):
        self.cursor.execute('INSERT INTO sos_logs (user_id, latitude, longitude, timestamp) VALUES (?, ?, ?, ?)',
                            (user_id, latitude, longitude, datetime.now().isoformat()))
        self.connection.commit()

    def save_document(self, uploader_id, doc_name, encrypted_file, key):
        self.cursor.execute(
            'INSERT INTO documents (uploader_id, doc_name, encrypted_file, key, upload_time) VALUES (?, ?, ?, ?, ?)',
            (uploader_id, doc_name, encrypted_file, key, datetime.now().isoformat()))
        self.connection.commit()

    def get_documents(self):
        self.cursor.execute('SELECT id, doc_name, upload_time FROM documents')
        return self.cursor.fetchall()

    def get_document(self, doc_id):
        self.cursor.execute('SELECT doc_name, encrypted_file, key FROM documents WHERE id = ?', (doc_id,))
        return self.cursor.fetchone()
