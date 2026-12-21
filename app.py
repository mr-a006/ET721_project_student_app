import os
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
import uuid
from config import get_db_connection

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY")

UPLOAD_FOLDER = os.path.join('static', 'uploads')
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024
os.makedirs(UPLOAD_FOLDER, exist_ok=True)


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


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


@app.route('/blogs', methods=['GET', 'POST'])
@login_required
def blogs():
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    if request.method == 'POST':
        title = request.form['title'].strip()
        content = request.form['content'].strip()
        category = request.form.get('category', 'General')

        if not title or not content:
            flash('Title and content are required.')
        else:
            cursor.execute(
                """INSERT INTO blogs
                (user_id, title, content, category)
                VALUES (%s, %s, %s, %s)""",
                (session['user_id'], title, content, category)
            )
            connection.commit()
            flash('Blog post created successfully.')

    cursor.execute(
        """SELECT blogs.*, users.username
        FROM blogs
        JOIN users ON blogs.user_id = users.id
        ORDER BY blogs.created_at DESC"""
    )
    all_blogs = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template('blogs.html', blogs=all_blogs)


@app.route('/blog/<int:blog_id>')
@login_required
def blog_detail(blog_id):
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    cursor.execute(
        """SELECT blogs.*, users.username
        FROM blogs
        JOIN users ON blogs.user_id = users.id
        WHERE blogs.id = %s""",
        (blog_id,)
    )
    blog = cursor.fetchone()

    if not blog:
        cursor.close()
        connection.close()
        flash('Blog post not found.')
        return redirect(url_for('blogs'))

    cursor.execute(
        """SELECT comments.*, users.username
        FROM comments
        JOIN users ON comments.user_id = users.id
        WHERE comments.blog_id = %s
        ORDER BY comments.created_at ASC""",
        (blog_id,)
    )
    comments = cursor.fetchall()

    cursor.execute(
        "SELECT COUNT(*) AS total FROM likes WHERE blog_id = %s",
        (blog_id,)
    )
    likes = cursor.fetchone()['total']

    cursor.execute(
        "SELECT id FROM likes WHERE blog_id = %s AND user_id = %s",
        (blog_id, session['user_id'])
    )
    user_liked = cursor.fetchone() is not None

    cursor.close()
    connection.close()

    return render_template(
        'blog_detail.html',
        blog=blog,
        comments=comments,
        likes=likes,
        user_liked=user_liked
    )


@app.route('/edit_blog/<int:blog_id>', methods=['GET', 'POST'])
@login_required
def edit_blog(blog_id):
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    cursor.execute(
        "SELECT * FROM blogs WHERE id = %s AND user_id = %s",
        (blog_id, session['user_id'])
    )
    blog = cursor.fetchone()

    if not blog:
        cursor.close()
        connection.close()
        flash('Blog post not found or you do not have permission to edit it.')
        return redirect(url_for('blogs'))

    if request.method == 'POST':
        title = request.form['title'].strip()
        content = request.form['content'].strip()
        category = request.form.get('category', 'General')

        if not title or not content:
            flash('Title and content are required.')
        else:
            cursor.execute(
                """UPDATE blogs
                SET title = %s, content = %s, category = %s
                WHERE id = %s AND user_id = %s""",
                (title, content, category, blog_id, session['user_id'])
            )
            connection.commit()

            cursor.close()
            connection.close()

            flash('Blog post updated successfully.')
            return redirect(url_for('blog_detail', blog_id=blog_id))

    cursor.close()
    connection.close()

    return render_template('edit_blog.html', blog=blog)


@app.route('/delete_blog/<int:blog_id>', methods=['POST'])
@login_required
def delete_blog(blog_id):
    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute(
        "SELECT id FROM blogs WHERE id = %s AND user_id = %s",
        (blog_id, session['user_id'])
    )

    if not cursor.fetchone():
        cursor.close()
        connection.close()
        flash('Blog post not found or you do not have permission to delete it.')
        return redirect(url_for('blogs'))

    cursor.execute(
        "DELETE FROM comments WHERE blog_id = %s",
        (blog_id,)
    )
    cursor.execute(
        "DELETE FROM likes WHERE blog_id = %s",
        (blog_id,)
    )
    cursor.execute(
        "DELETE FROM blogs WHERE id = %s AND user_id = %s",
        (blog_id, session['user_id'])
    )

    connection.commit()
    cursor.close()
    connection.close()

    flash('Blog post deleted successfully.')
    return redirect(url_for('blogs'))


@app.route('/add_comment/<int:blog_id>', methods=['POST'])
@login_required
def add_comment(blog_id):
    comment = request.form['comment'].strip()

    if not comment:
        flash('Comment cannot be empty.')
        return redirect(url_for('blog_detail', blog_id=blog_id))

    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute(
        "SELECT id FROM blogs WHERE id = %s",
        (blog_id,)
    )
    blog = cursor.fetchone()

    if not blog:
        cursor.close()
        connection.close()
        flash('Blog post not found.')
        return redirect(url_for('blogs'))

    cursor.execute(
        """INSERT INTO comments (blog_id, user_id, comment)
        VALUES (%s, %s, %s)""",
        (blog_id, session['user_id'], comment)
    )

    connection.commit()
    cursor.close()
    connection.close()

    flash('Comment added successfully.')
    return redirect(url_for('blog_detail', blog_id=blog_id))


@app.route('/like_blog/<int:blog_id>', methods=['POST'])
@login_required
def like_blog(blog_id):
    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute(
        "SELECT id FROM blogs WHERE id = %s",
        (blog_id,)
    )
    blog = cursor.fetchone()

    if not blog:
        cursor.close()
        connection.close()
        flash('Blog post not found.')
        return redirect(url_for('blogs'))

    cursor.execute(
        "SELECT id FROM likes WHERE blog_id = %s AND user_id = %s",
        (blog_id, session['user_id'])
    )
    existing_like = cursor.fetchone()

    if existing_like:
        cursor.execute(
            "DELETE FROM likes WHERE blog_id = %s AND user_id = %s",
            (blog_id, session['user_id'])
        )
    else:
        cursor.execute(
            "INSERT INTO likes (blog_id, user_id) VALUES (%s, %s)",
            (blog_id, session['user_id'])
        )

    connection.commit()
    cursor.close()
    connection.close()

    return redirect(url_for('blog_detail', blog_id=blog_id))


@app.route('/images', methods=['GET', 'POST'])
@login_required
def images():
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    if request.method == 'POST':
        if 'image' not in request.files:
            flash('Please select an image.')
            cursor.close()
            connection.close()
            return redirect(url_for('images'))

        file = request.files['image']
        subject = request.form.get('subject', '').strip()
        description = request.form.get('description', '').strip()

        if file.filename == '':
            flash('Please select an image.')
        elif not allowed_file(file.filename):
            flash('Only PNG, JPG, JPEG, GIF, and WEBP files are allowed.')
        else:
            filename = secure_filename(file.filename)
            filename = str(uuid.uuid4()) + '_' + filename
            file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))

            cursor.execute(
                """INSERT INTO images (user_id, filename, subject, description)
                VALUES (%s, %s, %s, %s)""",
                (session['user_id'], filename, subject, description)
            )
            connection.commit()
            flash('Image uploaded successfully.')

    cursor.execute(
        "SELECT * FROM images WHERE user_id = %s ORDER BY uploaded_at DESC",
        (session['user_id'],)
    )
    all_images = cursor.fetchall()

    cursor.close()
    connection.close()

    return render_template('images.html', images=all_images)


@app.route('/delete_image/<int:image_id>', methods=['POST'])
@login_required
def delete_image(image_id):
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=True)

    cursor.execute(
        "SELECT * FROM images WHERE id = %s AND user_id = %s",
        (image_id, session['user_id'])
    )
    image = cursor.fetchone()

    if image:
        image_path = os.path.join(app.config['UPLOAD_FOLDER'], image['filename'])
        if os.path.exists(image_path):
            os.remove(image_path)

        cursor.execute(
            "DELETE FROM images WHERE id = %s AND user_id = %s",
            (image_id, session['user_id'])
        )
        connection.commit()
        flash('Image deleted successfully.')
    else:
        flash('Image not found.')

    cursor.close()
    connection.close()

    return redirect(url_for('images'))


@app.errorhandler(413)
def file_too_large(error):
    flash('Image is too large. Maximum file size is 16 MB.')
    return redirect(url_for('images'))


@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out.')
    return redirect(url_for('login'))


if __name__ == '__main__':
    if not app.secret_key:
        raise RuntimeError("FLASK_SECRET_KEY is missing from .env")

    app.run(host='0.0.0.0', port=5000, debug=True)