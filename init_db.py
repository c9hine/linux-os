# -*- coding: utf-8 -*-
import sqlite3
import os
from datetime import datetime

# 数据库路径
DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'homework.db')


def init_db():
    conn = None
    try:
        # 连接数据库
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()

        # -------------------------- 1. 创建数据表 --------------------------
        # 作业主表
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS homework (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            subject TEXT NOT NULL,
            deadline TEXT NOT NULL,
            description TEXT,
            total INTEGER DEFAULT 0,
            submitted INTEGER DEFAULT 0,
            create_time TEXT NOT NULL
        )
        ''')

        # 提交记录表：增加唯一约束，防止同一学生重复提交同一作业
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS submit_record (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            homework_id INTEGER NOT NULL,
            student_name TEXT NOT NULL,
            status TEXT DEFAULT 'Submitted',
            submit_time TEXT NOT NULL,
            FOREIGN KEY (homework_id) REFERENCES homework(id),
            UNIQUE(homework_id, student_name)
        )
        ''')

        # -------------------------- 2. 插入测试数据（仅表为空时执行） --------------------------
        # 查询作业表数据量，为空才插入测试数据，保证多次运行不重复
        cursor.execute("SELECT COUNT(*) FROM homework")
        count = cursor.fetchone()[0]

        if count == 0:
            now_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

            # 批量插入测试作业
            test_homework = [
                (
                    'Linux Lab Report',
                    'Operating System',
                    '2026-12-15',
                    'Complete the lab and submit the report',
                    40,
                    12,
                    now_time
                ),
                (
                    'Data Structure Exercise',
                    'Algorithm',
                    '2026-12-20',
                    'Finish the programming tasks',
                    40,
                    8,
                    now_time
                )
            ]
            cursor.executemany(
                "INSERT INTO homework (title, subject, deadline, description, total, submitted, create_time) "
                "VALUES (?, ?, ?, ?, ?, ?, ?)",
                test_homework
            )

            # 配套插入几条提交记录示例，和作业提交数对应
            test_records = [
                (1, 'Zhang San', 'Submitted', now_time),
                (1, 'Li Si', 'Submitted', now_time),
                (1, 'Wang Wu', 'Submitted', now_time),
                (2, 'Zhao Liu', 'Submitted', now_time),
                (2, 'Sun Qi', 'Submitted', now_time)
            ]
            cursor.executemany(
                "INSERT OR IGNORE INTO submit_record (homework_id, student_name, status, submit_time) "
                "VALUES (?, ?, ?, ?)",
                test_records
            )

            conn.commit()
            print('Database initialized successfully. Test data inserted.')
        else:
            print('Database already exists. Skip test data insertion.')

    except Exception as e:
        print(f'Database initialization failed: {str(e)}')
        if conn:
            conn.rollback()
    finally:
        if conn:
            conn.close()


if __name__ == '__main__':
    init_db()
