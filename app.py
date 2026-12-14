import os
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
from config import get_db_connection

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY")


def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in first.')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function


@app.route('/')
def index():
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))


@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        username = request.form['username'].strip()
        email = request.form['email'].strip().lower()
        password = request.form['password']

        if not username or not email or not password:
            flash('All fields are required.')
            return redirect(url_for('signup'))

        if len(password) < 8:
            flash('Password must contain at least 8 characters.')
            return redirect(url_for('signup'))

        hashed_password = generate_password_hash(password)
        connection = get_db_connection()
        cursor = connection.cursor()

        try:
            cursor.execute(
                "INSERT INTO users (username, email, password) VALUES (%s, %s, %s)",
                (username, email, hashed_password)
            )
            connection.commit()
            flash('Registration successful! Please log in.')
            return redirect(url_for('login'))

        except Exception:
            connection.rollback()
            flash('Email already registered or registration failed.')
            return redirect(url_for('signup'))

        finally:
            cursor.close()
            connection.close()

    return render_template('signup.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email'].strip().lower()
        password = request.form['password']

        connection = get_db_connection()
        cursor = connection.cursor(dictionary=True)

        cursor.execute(
            "SELECT * FROM users WHERE email = %s",
            (email,)
        )
        user = cursor.fetchone()

        cursor.close()
        connection.close()

        if user and check_password_hash(user['password'], password):
            session.clear()
            session['user_id'] = user['id']
            session['username'] = user['username']
            flash('Welcome back!')
            return redirect(url_for('dashboard'))

        flash('Invalid email or password.')

    return render_template('login.html')


@app.route('/dashboard')
@login_required
def dashboard():
    return render_template('dashboard.html')


@app.route('/tasks', methods=['GET', 'POST'])
@login_required
def tasks():
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    if request.method == 'POST':
        title = request.form['title'].strip()
        description = request.form.get('description', '').strip()
        category = request.form.get('category', 'Academic')
        due_date = request.form.get('due_date') or None

        if not title:
            flash('Task title is required.')
        else:
            cursor.execute(
                """INSERT INTO tasks
                (user_id, title, description, category, due_date)
                VALUES (%s, %s, %s, %s, %s)""",
                (session['user_id'], title, description, category, due_date)
            )
            connection.commit()
            flash('Task added successfully.')

    cursor.execute(
        """SELECT * FROM tasks
        WHERE user_id = %s
        ORDER BY completed ASC, due_date ASC, created_at DESC""",
        (session['user_id'],)
    )
    all_tasks = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template('tasks.html', tasks=all_tasks)


@app.route('/edit_task/<int:task_id>', methods=['GET', 'POST'])
@login_required
def edit_task(task_id):
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    cursor.execute(
        "SELECT * FROM tasks WHERE id = %s AND user_id = %s",
        (task_id, session['user_id'])
    )
    task = cursor.fetchone()

    if not task:
        cursor.close()
        connection.close()
        flash('Task not found.')
        return redirect(url_for('tasks'))

    if request.method == 'POST':
        title = request.form['title'].strip()
        description = request.form.get('description', '').strip()
        category = request.form.get('category', 'Academic')
        due_date = request.form.get('due_date') or None

        if not title:
            flash('Task title is required.')
        else:
            cursor.execute(
                """UPDATE tasks
                SET title = %s, description = %s,
                    category = %s, due_date = %s
                WHERE id = %s AND user_id = %s""",
                (title, description, category, due_date,
                 task_id, session['user_id'])
            )
            connection.commit()

            cursor.close()
            connection.close()

            flash('Task updated successfully.')
            return redirect(url_for('tasks'))

    cursor.close()
    connection.close()

    return render_template('edit_task.html', task=task)


@app.route('/complete_task/<int:task_id>', methods=['POST'])
@login_required
def complete_task(task_id):
    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute(
        """UPDATE tasks
        SET completed = NOT completed
        WHERE id = %s AND user_id = %s""",
        (task_id, session['user_id'])
    )

    connection.commit()
    cursor.close()
    connection.close()

    return redirect(url_for('tasks'))


@app.route('/delete_task/<int:task_id>', methods=['POST'])
@login_required
def delete_task(task_id):
    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute(
        "DELETE FROM tasks WHERE id = %s AND user_id = %s",
        (task_id, session['user_id'])
    )

    connection.commit()
    cursor.close()
    connection.close()

    flash('Task deleted successfully.')
    return redirect(url_for('tasks'))


@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out.')
    return redirect(url_for('login'))


if __name__ == '__main__':
    if not app.secret_key:
        raise RuntimeError("FLASK_SECRET_KEY is missing from .env")

    app.run(host='0.0.0.0', port=5000, debug=True)