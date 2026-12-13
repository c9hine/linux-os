# -*- coding: utf-8 -*-
from flask import Flask, render_template_string, request, redirect, url_for, g
import sqlite3
import os

app = Flask(__name__)
DB_PATH = os.path.join(os.path.dirname(__file__), 'homework.db')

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

@app.route('/')
def index():
    db = get_db()
    cur = db.execute("SELECT * FROM homework ORDER BY deadline ASC")
    homework_list = cur.fetchall()
    return render_template_string(HTML_TEMPLATE, homework_list=homework_list)

@app.route('/add', methods=['POST'])
def add_homework():
    title = request.form['title']
    subject = request.form['subject']
    deadline = request.form['deadline']
    description = request.form['description']
    total = int(request.form['total'])

    db = get_db()
    db.execute(
        "INSERT INTO homework (title, subject, deadline, description, total) "
        "VALUES (?, ?, ?, ?, ?)",
        (title, subject, deadline, description, total)
    )
    db.commit()
    return redirect(url_for('index'))

@app.route('/edit/<int:hw_id>')
def edit_homework(hw_id):
    db = get_db()
    hw = db.execute(
        "SELECT * FROM homework WHERE id = ?", (hw_id,)
    ).fetchone()
    return render_template_string(EDIT_TEMPLATE, hw=hw)

@app.route('/update/<int:hw_id>', methods=['POST'])
def update_homework(hw_id):
    title = request.form['title']
    subject = request.form['subject']
    deadline = request.form['deadline']
    description = request.form['description']
    total = int(request.form['total'])

    db = get_db()
    db.execute(
        "UPDATE homework SET title=?, subject=?, deadline=?, "
        "description=?, total=? WHERE id=?",
        (title, subject, deadline, description, total, hw_id)
    )
    db.commit()
    return redirect(url_for('index'))

@app.route('/delete/<int:hw_id>')
def delete_homework(hw_id):
    db = get_db()
    db.execute("DELETE FROM homework WHERE id = ?", (hw_id,))
    db.execute(
        "DELETE FROM submit_record WHERE homework_id = ?", (hw_id,)
    )
    db.commit()
    return redirect(url_for('index'))

@app.route('/submit/<int:hw_id>', methods=['POST'])
def submit_homework(hw_id):
    student_name = request.form['student_name']
    db = get_db()
    db.execute(
        "INSERT INTO submit_record (homework_id, student_name) VALUES (?, ?)",
        (hw_id, student_name)
    )
    db.execute(
        "UPDATE homework SET submitted = submitted + 1 WHERE id = ?",
        (hw_id,)
    )
    db.commit()
    return redirect(url_for('index'))

HTML_TEMPLATE = '''
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>Homework Submission System</title>
    <style>
        body { font-family: Arial; max-width: 1000px; margin: 30px auto; padding: 0 20px; }
        h1 { color: #333; border-bottom: 2px solid #4a90e2; padding-bottom: 10px; }
        .card { background: #f5f7fa; padding: 20px; border-radius: 8px; margin-bottom: 20px; }
        table { width: 100%; border-collapse: collapse; margin-top: 15px; }
        th, td { padding: 12px; text-align: left; border-bottom: 1px solid #ddd; }
        th { background: #4a90e2; color: white; }
        .btn { padding: 6px 14px; border: none; border-radius: 4px; cursor: pointer; text-decoration: none; display: inline-block; }
        .btn-primary { background: #4a90e2; color: white; }
        .btn-danger { background: #e74c3c; color: white; }
        .btn-success { background: #2ecc71; color: white; }
        .form-row { margin: 8px 0; }
        input, textarea { padding: 6px; width: 200px; border: 1px solid #ccc; border-radius: 4px; }
        textarea { vertical-align: top; }
    </style>
</head>
<body>
    <h1>Class Homework Submission System</h1>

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
                <button type="submit" class="btn btn-primary">Publish</button>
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
                <button class="btn btn-success"
                        onclick="document.getElementById('submit{{ hw.id }}').style.display='block'">
                    Record Submission
                </button>
                <div id="submit{{ hw.id }}" style="display:none; margin-top:8px;">
                    <form action="/submit/{{ hw.id }}" method="post">
                        <input type="text" name="student_name"
                               placeholder="Student Name" required>
                        <button type="submit" class="btn btn-success">Confirm</button>
                    </form>
                </div>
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
        .btn { padding: 8px 20px; background: #4a90e2; color: white; border: none; border-radius: 4px; cursor: pointer; }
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
        <a href="/" style="margin-left:20px;">Back to List</a>
    </form>
</body>
</html>
'''

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
