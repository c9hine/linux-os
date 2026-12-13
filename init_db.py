# -*- coding: utf-8 -*-
import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), 'homework.db')

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute('''
    CREATE TABLE IF NOT EXISTS homework (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        subject TEXT NOT NULL,
        deadline TEXT NOT NULL,
        description TEXT,
        total INTEGER DEFAULT 0,
        submitted INTEGER DEFAULT 0,
        create_time TEXT DEFAULT (datetime('now','localtime'))
    )
    ''')

    cursor.execute('''
    CREATE TABLE IF NOT EXISTS submit_record (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        homework_id INTEGER NOT NULL,
        student_name TEXT NOT NULL,
        status TEXT DEFAULT 'Submitted',
        submit_time TEXT DEFAULT (datetime('now','localtime')),
        FOREIGN KEY (homework_id) REFERENCES homework(id)
    )
    ''')

    cursor.execute(
        "INSERT INTO homework (title, subject, deadline, description, total, submitted) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        ('Linux Lab Report', 'Operating System', '2026-12-15',
         'Complete the lab and submit the report', 40, 12)
    )

    cursor.execute(
        "INSERT INTO homework (title, subject, deadline, description, total, submitted) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        ('Data Structure Exercise', 'Algorithm', '2026-12-20',
         'Finish the programming tasks', 40, 8)
    )

    conn.commit()
    conn.close()
    print('Database initialized successfully.')

if __name__ == '__main__':
    init_db()
