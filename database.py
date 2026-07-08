import sqlite3

def init_db():

    conn = sqlite3.connect('tracker.db')
    cursor = conn.cursor()

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            is_completed BOOLEAN NOT NULL DEFAULT 0
        )
    ''')

    conn.commit()
    conn.close()
    print("База зроблена!")

if __name__ == '__main__':
    init_db()