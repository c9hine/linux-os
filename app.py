# -*- coding: utf-8 -*-
from flask import Flask, render_template_string, request, redirect, url_for, g
import sqlite3
import os
from datetime import datetime

app = Flask(__name__)
DB_PATH = os.path.join(os.path.dirname(__file__), 'homework.db')

# -------------------------- Database Core Logic --------------------------
def get_db():
    db = getattr(g, '_database', None)
    if db is None:
        db = g._database = sqlite3.connect(DB_PATH)
        db.row_factory = sqlite3.Row
    return db

@app.teardown_appcontext
def close_connection(exception):
    db = getattr(g, '_database', None)
    if db is not None:
        db.close()

def init_db():
    """Auto initialize database tables on first run"""
    db = get_db()
    # Homework main table
    db.execute('''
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
    # Submission record table, unique constraint prevents duplicate submission
    db.execute('''
    CREATE TABLE IF NOT EXISTS submit_record (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        homework_id INTEGER NOT NULL,
        student_name TEXT NOT NULL,
        status TEXT DEFAULT 'Submitted',
        submit_time TEXT NOT NULL,
        UNIQUE(homework_id, student_name)
    )
    ''')
    db.commit()

# -------------------------- Page Routes --------------------------
# Homepage: student view + homework list + subject filter
@app.route('/')
def index():
    subject = request.args.get('subject', '')
    db = get_db()
    
    if subject:
        cur = db.execute("SELECT * FROM homework WHERE subject = ? ORDER BY deadline ASC", (subject,))
    else:
        cur = db.execute("SELECT * FROM homework ORDER BY deadline ASC")
    
    homework_list = cur.fetchall()
    return render_template_string(INDEX_TEMPLATE, 
                                homework_list=homework_list, 
                                current_subject=subject)

# Teacher portal: homework CRUD management
@app.route('/teacher')
def teacher():
    db = get_db()
    cur = db.execute("SELECT * FROM homework ORDER BY deadline DESC")
    homework_list = cur.fetchall()
    return render_template_string(TEACHER_TEMPLATE, homework_list=homework_list)

# Add new homework
@app.route('/add', methods=['POST'])
def add_homework():
    title = request.form['title']
    subject = request.form['subject']
    deadline = request.form['deadline']
    description = request.form['description']
    total = int(request.form['total'])
    create_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

    db = get_db()
    db.execute(
        "INSERT INTO homework (title, subject, deadline, description, total, create_time) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (title, subject, deadline, description, total, create_time)
    )
    db.commit()
    return redirect(url_for('teacher'))

# Edit homework page
@app.route('/edit/<int:hw_id>')
def edit_homework(hw_id):
    db = get_db()
    hw = db.execute("SELECT * FROM homework WHERE id = ?", (hw_id,)).fetchone()
    return render_template_string(EDIT_TEMPLATE, hw=hw)

# Update homework
@app.route('/update/<int:hw_id>', methods=['POST'])
def update_homework(hw_id):
    title = request.form['title']
    subject = request.form['subject']
    deadline = request.form['deadline']
    description = request.form['description']
    total = int(request.form['total'])
    db = get_db()
    db.execute(
        "UPDATE homework SET title=?, subject=?, deadline=?, description=?, total=? WHERE id=?",
        (title, subject, deadline, description, total, hw_id)
    )
    db.commit()
    return redirect(url_for('teacher'))

# Delete homework
@app.route('/delete/<int:hw_id>')
def delete_homework(hw_id):
    db = get_db()
    db.execute("DELETE FROM homework WHERE id = ?", (hw_id,))
    db.execute("DELETE FROM submit_record WHERE homework_id = ?", (hw_id,))
    db.commit()
    return redirect(url_for('teacher'))

# Student submission page
@app.route('/student/<int:hw_id>')
def student_page(hw_id):
    db = get_db()
    hw = db.execute("SELECT * FROM homework WHERE id = ?", (hw_id,)).fetchone()
    submitted_list = db.execute(
        "SELECT student_name, submit_time FROM submit_record WHERE homework_id = ? ORDER BY submit_time",
        (hw_id,)
    ).fetchall()
    return render_template_string(STUDENT_TEMPLATE, homework=hw, submitted_list=submitted_list)

# Submit homework registration (prevent duplicate submission)
@app.route('/submit/<int:hw_id>', methods=['POST'])
def submit_homework(hw_id):
    student_name = request.form['student_name'].strip()
    submit_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    
    db = get_db()
    # Insert ignore: if already submitted, no duplicate count
    cursor = db.execute(
        "INSERT OR IGNORE INTO submit_record (homework_id, student_name, submit_time) VALUES (?, ?, ?)",
        (hw_id, student_name, submit_time)
    )
    # Update submission count only if insert succeeds
    if cursor.rowcount > 0:
        db.execute("UPDATE homework SET submitted = submitted + 1 WHERE id = ?", (hw_id,))
        db.commit()
    
    return redirect(url_for('student_page', hw_id=hw_id))

# Submission statistics page
@app.route('/stats/<int:hw_id>')
def stats_page(hw_id):
    db = get_db()
    hw = db.execute("SELECT * FROM homework WHERE id = ?", (hw_id,)).fetchone()
    submitted_list = db.execute(
        "SELECT student_name, submit_time FROM submit_record WHERE homework_id = ? ORDER BY submit_time",
        (hw_id,)
    ).fetchall()
    unsubmitted_count = hw['total'] - hw['submitted']
    return render_template_string(STATS_TEMPLATE, 
                                homework=hw, 
                                submitted_list=submitted_list,
                                unsubmitted_count=unsubmitted_count)

# -------------------------- Frontend Templates --------------------------
INDEX_TEMPLATE = '''
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>Homework Submission System</title>
    <style>
        body { font-family: Arial; max-width: 1000px; margin: 30px auto; padding: 0 20px; }
        h1 { color: #333; border-bottom: 2px solid #4a90e2; padding-bottom: 10px; }
        .filter-bar { margin: 15px 0; padding: 10px; background: #f5f7fa; border-radius: 6px; }
        .card { background: #f5f7fa; padding: 20px; border-radius: 8px; margin-bottom: 20px; }
        table { width: 100%; border-collapse: collapse; margin-top: 15px; }
        th, td { padding: 12px; text-align: left; border-bottom: 1px solid #ddd; }
        th { background: #4a90e2; color: white; }
        .btn { padding: 6px 14px; border: none; border-radius: 4px; cursor: pointer; text-decoration: none; display: inline-block; color: white; }
        .btn-primary { background: #4a90e2; }
        .btn-success { background: #2ecc71; }
        .btn-warning { background: #f39c12; }
        input { padding: 6px; border: 1px solid #ccc; border-radius: 4px; }
        .nav-link { float: right; margin-top: 10px; }
    </style>
</head>
<body>
    <h1>
        Class Homework Submission System
        <a href="/teacher" class="btn btn-warning nav-link">Teacher Portal</a>
    </h1>
    <div class="filter-bar">
        <form method="get">
            Filter by Subject: 
            <input type="text" name="subject" value="{{ current_subject }}" placeholder="Enter subject name">
            <button type="submit" class="btn btn-primary">Search</button>
            <a href="/" class="btn btn-primary">Show All</a>
        </form>
    </div>
    <table>
        <tr>
            <th>ID</th>
            <th>Title</th>
            <th>Subject</th>
            <th>Deadline</th>
            <th>Progress</th>
            <th>Actions</th>
        </tr>
        {% for hw in homework_list %}
        <tr>
            <td>{{ hw.id }}</td>
            <td>{{ hw.title }}</td>
            <td>{{ hw.subject }}</td>
            <td>{{ hw.deadline }}</td>
            <td>{{ hw.submitted }} / {{ hw.total }}</td>
            <td>
                <a href="/student/{{ hw.id }}" class="btn btn-success">Submit Homework</a>
                <a href="/stats/{{ hw.id }}" class="btn btn-primary">View Stats</a>
            </td>
        </tr>
        {% endfor %}
    </table>
</body>
</html>
'''

TEACHER_TEMPLATE = '''
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>Teacher - Homework Management</title>
    <style>
        body { font-family: Arial; max-width: 1000px; margin: 30px auto; padding: 0 20px; }
        h1 { color: #333; border-bottom: 2px solid #4a90e2; padding-bottom: 10px; }
        .card { background: #f5f7fa; padding: 20px; border-radius: 8px; margin-bottom: 20px; }
        table { width: 100%; border-collapse: collapse; margin-top: 15px; }
        th, td { padding: 12px; text-align: left; border-bottom: 1px solid #ddd; }
        th { background: #4a90e2; color: white; }
        .btn { padding: 6px 14px; border: none; border-radius: 4px; cursor: pointer; text-decoration: none; display: inline-block; color: white; }
        .btn-primary { background: #4a90e2; }
        .btn-danger { background: #e74c3c; }
        .btn-success { background: #2ecc71; }
        .form-row { margin: 8px 0; }
        input, textarea { padding: 6px; width: 200px; border: 1px solid #ccc; border-radius: 4px; }
        textarea { vertical-align: top; }
    </style>
</head>
<body>
    <h1>Teacher Portal - Homework Management</h1>
    <a href="/" class="btn btn-primary">Back to Home</a>
    <div class="card">
        <h3>Publish New Homework</h3>
        <form action="/add" method="post">
            <div class="form-row">
                Homework Title: <input type="text" name="title" required>
                Subject: <input type="text" name="subject" required>
            </div>
            <div class="form-row">
                Deadline: <input type="date" name="deadline" required>
                Class Size: <input type="number" name="total" value="40" required>
            </div>
            <div class="form-row">
                Description: <textarea name="description" rows="2"></textarea>
                <button type="submit" class="btn btn-success">Publish</button>
            </div>
        </form>
    </div>
    <table>
        <tr>
            <th>ID</th>
            <th>Title</th>
            <th>Subject</th>
            <th>Deadline</th>
            <th>Progress</th>
            <th>Actions</th>
        </tr>
        {% for hw in homework_list %}
        <tr>
            <td>{{ hw.id }}</td>
            <td>{{ hw.title }}</td>
            <td>{{ hw.subject }}</td>
            <td>{{ hw.deadline }}</td>
            <td>{{ hw.submitted }} / {{ hw.total }}</td>
            <td>
                <a href="/edit/{{ hw.id }}" class="btn btn-primary">Edit</a>
                <a href="/delete/{{ hw.id }}" class="btn btn-danger"
                   onclick="return confirm('Are you sure to delete this homework?')">Delete</a>
                <a href="/stats/{{ hw.id }}" class="btn btn-primary">Stats</a>
            </td>
        </tr>
        {% endfor %}
    </table>
</body>
</html>
'''

EDIT_TEMPLATE = '''
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>Edit Homework</title>
    <style>
        body { font-family: Arial; max-width: 600px; margin: 50px auto; padding: 20px; }
        .form-row { margin: 15px 0; }
        label { display: inline-block; width: 110px; }
        input, textarea { padding: 8px; width: 300px; border: 1px solid #ccc; border-radius: 4px; }
        .btn { padding: 8px 20px; background: #4a90e2; color: white; border: none; border-radius: 4px; cursor: pointer; text-decoration: none; }
    </style>
</head>
<body>
    <h2>Edit Homework</h2>
    <form action="/update/{{ hw.id }}" method="post">
        <div class="form-row">
            <label>Title:</label>
            <input type="text" name="title" value="{{ hw.title }}" required>
        </div>
        <div class="form-row">
            <label>Subject:</label>
            <input type="text" name="subject" value="{{ hw.subject }}" required>
        </div>
        <div class="form-row">
            <label>Deadline:</label>
            <input type="date" name="deadline" value="{{ hw.deadline }}" required>
        </div>
        <div class="form-row">
            <label>Class Size:</label>
            <input type="number" name="total" value="{{ hw.total }}" required>
        </div>
        <div class="form-row">
            <label>Description:</label>
            <textarea name="description" rows="3">{{ hw.description }}</textarea>
        </div>
        <button type="submit" class="btn">Save Changes</button>
        <a href="/teacher" style="margin-left:20px;">Back</a>
    </form>
</body>
</html>
'''

STUDENT_TEMPLATE = '''
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>Submit Homework</title>
    <style>
        body { font-family: Arial; max-width: 800px; margin: 30px auto; padding: 20px; }
        .submit-box { border: 1px solid #eee; padding: 20px; border-radius: 8px; margin: 20px 0; background: #f8f9fa; }
        .list-item { padding: 8px 0; border-bottom: 1px solid #f0f0f0; }
        .btn { padding: 8px 20px; background: #2ecc71; color: white; border: none; border-radius: 4px; cursor: pointer; text-decoration: none; }
        input { padding: 8px; border: 1px solid #ccc; border-radius: 4px; }
    </style>
</head>
<body>
    <h2>{{ homework.title }}</h2>
    <p><strong>Subject:</strong> {{ homework.subject }}</p>
    <p><strong>Deadline:</strong> {{ homework.deadline }}</p>
    <p><strong>Description:</strong> {{ homework.description }}</p>
    <p><strong>Progress:</strong> {{ homework.submitted }} / {{ homework.total }} submitted</p>
    
    <div class="submit-box">
        <h3>Record Your Submission</h3>
        <form method="post">
            Your Name: <input type="text" name="student_name" required>
            <button type="submit" class="btn">Confirm Submit</button>
        </form>
    </div>
    <h3>Submitted Students</h3>
    {% for item in submitted_list %}
    <div class="list-item">{{ item.student_name }} - {{ item.submit_time }}</div>
    {% else %}
    <p>No submissions yet.</p>
    {% endfor %}
    <br>
    <a href="/">Back to Homework List</a>
</body>
</html>
'''

STATS_TEMPLATE = '''
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>Submission Statistics</title>
    <style>
        body { font-family: Arial; max-width: 800px; margin: 30px auto; padding: 20px; }
        .stat-box { border: 1px solid #eee; padding: 20px; border-radius: 8px; background: #f8f9fa; }
        .list-item { padding: 8px 0; border-bottom: 1px solid #f0f0f0; }
        .highlight { color: #e74c3c; font-weight: bold; }
        .btn { padding: 8px 20px; background: #4a90e2; color: white; border: none; border-radius: 4px; cursor: pointer; text-decoration: none; }
    </style>
</head>
<body>
    <h2>Submission Statistics - {{ homework.title }}</h2>
    <p><strong>Subject:</strong> {{ homework.subject }}</p>
    <p><strong>Deadline:</strong> {{ homework.deadline }}</p>
    <p><strong>Total Students:</strong> {{ homework.total }}</p>
    <p><strong>Submitted:</strong> {{ homework.submitted }}</p>
    <p><strong>Unsubmitted:</strong> <span class="highlight">{{ unsubmitted_count }}</span></p>
    
    <div class="stat-box">
        <h3>Submitted List</h3>
        {% for item in submitted_list %}
        <div class="list-item">{{ item.student_name }} - Submitted at {{ item.submit_time }}</div>
        {% else %}
        <p>No submissions yet.</p>
        {% endfor %}
    </div>
    <br>
    <a href="/" class="btn">Back to List</a>
</body>
</html>
'''

# -------------------------- Program Entry --------------------------
if __name__ == '__main__':
    # Initialize database before startup
    with app.app_context():
        init_db()
    # Disable debug in production
    app.run(host='0.0.0.0', port=5000, debug=False)
