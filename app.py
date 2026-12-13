import os
import uuid
import boto3

from dotenv import load_dotenv
from PIL import Image
from flask_wtf.csrf import CSRFProtect
from werkzeug.utils import secure_filename

from flask import Flask, render_template, request, redirect, flash, session, abort, url_for
from werkzeug.security import generate_password_hash, check_password_hash
from config import configure_database, mysql

app = Flask(__name__)
load_dotenv(os.path.join(app.root_path, '.env'))
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY')
if not app.config['SECRET_KEY']:
    raise RuntimeError("SECRET_KEY is missing. Check your .env file.")

csrf = CSRFProtect(app)

app.config['MAX_CONTENT_LENGTH'] = 5 * 1024 * 1024
app.config['UPLOAD_FOLDER'] = os.path.join(
    app.root_path, 'static', 'uploads'
)
app.config['SESSION_COOKIE_HTTPONLY'] = True
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'
app.config['SESSION_COOKIE_SECURE'] = (
    os.getenv('SESSION_COOKIE_SECURE', 'False').lower() == 'true'
)
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

S3_BUCKET_NAME = os.getenv('S3_BUCKET_NAME', '').strip()
AWS_REGION = os.getenv('AWS_REGION', 'us-east-1').strip()
s3 = boto3.client('s3', region_name=AWS_REGION)

configure_database(app)

def admin_required():
    if 'user_id' not in session:
        return redirect('/login')
    if session.get('user_role') != 'admin':
        abort(403)
    return None


def image_src(image_url):
    if not image_url:
        return ''
    if image_url.startswith('https://') and '.amazonaws.com/' in image_url:
        from urllib.parse import urlparse
        s3_key = urlparse(image_url).path.lstrip('/')
        return s3.generate_presigned_url(
            'get_object',
            Params={
                'Bucket': S3_BUCKET_NAME,
                'Key': s3_key
            },
            ExpiresIn=3600
        )
    if image_url.startswith('http://') or image_url.startswith('https://'):
        return image_url
    return url_for('static', filename=image_url)


app.jinja_env.globals['image_src'] = image_src


ALLOWED_EXTENSIONS = {'jpg', 'jpeg', 'png', 'webp'}


def save_item_image(file):
    if not file or not file.filename:
        return None

    original_name = secure_filename(file.filename)
    if '.' not in original_name:
        raise ValueError('Invalid image filename.')

    extension = original_name.rsplit('.', 1)[1].lower()
    if extension not in ALLOWED_EXTENSIONS:
        raise ValueError(
            'Only JPG, JPEG, PNG and WEBP images are allowed.'
        )

    try:
        image = Image.open(file.stream)
        image_format = image.format
        image.verify()
        file.stream.seek(0)
    except Exception:
        raise ValueError('The uploaded file is not a valid image.')

    format_by_extension = {
        'jpg': 'JPEG',
        'jpeg': 'JPEG',
        'png': 'PNG',
        'webp': 'WEBP',
    }
    if image_format != format_by_extension[extension]:
        raise ValueError('The image content does not match its file extension.')

    filename = f"{uuid.uuid4().hex}.{extension}"
    s3_key = f"items/{filename}"

    if S3_BUCKET_NAME:
        file.stream.seek(0)
        s3.upload_fileobj(
            file.stream,
            S3_BUCKET_NAME,
            s3_key,
            ExtraArgs={
                'ContentType': {
                    'jpg': 'image/jpeg',
                    'jpeg': 'image/jpeg',
                    'png': 'image/png',
                    'webp': 'image/webp',
                }[extension]
            }
        )
        if AWS_REGION == 'us-east-1':
            return f"https://{S3_BUCKET_NAME}.s3.amazonaws.com/{s3_key}"
        return f"https://{S3_BUCKET_NAME}.s3.{AWS_REGION}.amazonaws.com/{s3_key}"

    file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
    return f"uploads/{filename}"


# Home page
@app.route('/')
def home():
    return render_template('index.html')


# Registration
@app.route('/register', methods=['GET', 'POST'])
def register():

    if request.method == 'POST':

        name = request.form['name']
        email = request.form['email']
        password = request.form['password']

        if len(password) < 8:
            flash('Password must contain at least 8 characters.')
            return redirect('/register')

        cursor = mysql.connection.cursor()

        cursor.execute(
            "SELECT id FROM users WHERE email = %s",
            (email,)
        )

        if cursor.fetchone():
            cursor.close()
            flash('Email already registered!')
            return redirect('/register')

        hashed_password = generate_password_hash(password)

        cursor.execute(
            "INSERT INTO users (name, email, password) VALUES (%s, %s, %s)",
            (name, email, hashed_password)
        )

        mysql.connection.commit()
        cursor.close()

        flash('Registration successful! Please login.')
        return redirect('/login')

    return render_template('register.html')


# Login
@app.route('/login', methods=['GET', 'POST'])
def login():

    if request.method == 'POST':

        email = request.form['email']
        password = request.form['password']

        cursor = mysql.connection.cursor()

        cursor.execute(
            "SELECT * FROM users WHERE email = %s",
            (email,)
        )

        user = cursor.fetchone()
        cursor.close()

        if user and check_password_hash(user['password'], password):

            session['user_id'] = user['id']
            session['user_name'] = user['name']
            session['user_role'] = user['role']

            flash('Login successful!')
            if user['role'] == 'admin':
                return redirect('/admin-dashboard')
            return redirect('/dashboard')

        flash('Invalid email or password!')
        return redirect('/login')

    return render_template('login.html')


# Dashboard
@app.route('/dashboard')
def dashboard():

    if 'user_id' not in session:
        return redirect('/login')

    if session.get('user_role') == 'admin':
        return redirect('/admin-dashboard')

    user_id = session['user_id']

    cursor = mysql.connection.cursor()

    # Count lost items reported by this user
    cursor.execute("""
        SELECT COUNT(*) AS total
        FROM items
        WHERE user_id = %s AND item_type = 'lost'
    """, (user_id,))
    lost_items = cursor.fetchone()['total']

    # Count found items reported by this user
    cursor.execute("""
        SELECT COUNT(*) AS total
        FROM items
        WHERE user_id = %s AND item_type = 'found'
    """, (user_id,))
    found_items = cursor.fetchone()['total']

    # Count claims submitted by this user
    cursor.execute("""
        SELECT COUNT(*) AS total
        FROM claims
        WHERE claimant_id = %s
    """, (user_id,))
    my_claims = cursor.fetchone()['total']

    # Count returned items reported by this user
    cursor.execute("""
        SELECT COUNT(*) AS total
        FROM items
        WHERE user_id = %s AND status = 'returned'
    """, (user_id,))
    returned_items = cursor.fetchone()['total']

    cursor.close()

    return render_template(
        'dashboard.html',
        user_name=session['user_name'],
        lost_items=lost_items,
        found_items=found_items,
        my_claims=my_claims,
        returned_items=returned_items
    )


# Logout
@app.route('/logout')
def logout():

    session.clear()
    flash('You have been logged out.')

    return redirect('/login')


# Database test
@app.route('/test-db')
def test_db():

    cursor = mysql.connection.cursor()
    cursor.execute("SELECT DATABASE()")
    database = cursor.fetchone()
    cursor.close()

    return f"MySQL Connected Successfully! Database: {database['DATABASE()']}"


@app.route('/report-item', methods=['GET', 'POST'])
def report_item():

    if 'user_id' not in session:
        return redirect('/login')

    if request.method == 'POST':

        item_type = request.form.get('item_type', '').strip()
        title = request.form.get('title', '').strip()
        category = request.form.get('category', '').strip()
        location = request.form.get('location', '').strip()
        description = request.form.get('description', '').strip()

        if item_type not in ['lost', 'found']:
            flash('Please select a valid report type.')
            return redirect('/report-item')

        if not all([title, category, location, description]):
            flash('Please complete all required fields.')
            return redirect('/report-item')

        image = request.files.get('image')
        image_url = None

        if image and image.filename:
            try:
                image_url = save_item_image(image)
            except ValueError as error:
                flash(str(error))
                return redirect('/report-item')

        cursor = mysql.connection.cursor()

        cursor.execute("""
            INSERT INTO items
            (user_id, title, description, category, location, item_type, image_url)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """, (
            session['user_id'],
            title,
            description,
            category,
            location,
            item_type,
            image_url
        ))

        mysql.connection.commit()
        cursor.close()

        flash('Your item report has been submitted successfully!')
        return redirect('/dashboard')

    item_type = request.args.get('type', '')

    if item_type not in ['lost', 'found']:
        item_type = ''

    return render_template(
        'report_item.html',
        selected_type=item_type
    )


@app.route('/browse-items')
def browse_items():

    search = request.args.get('q', '').strip()
    category = request.args.get('category', '').strip()
    item_type = request.args.get('type', '').strip()

    cursor = mysql.connection.cursor()

    query = """
        SELECT
            items.id,
            items.title,
            items.description,
            items.category,
            items.location,
            items.item_type,
            items.image_url,
            items.status,
            items.created_at,
            users.name AS reporter_name
        FROM items
        JOIN users ON items.user_id = users.id
        WHERE items.status = 'open'
    """

    params = []

    if search:
        query += """
            AND (
                items.title LIKE %s
                OR items.description LIKE %s
                OR items.location LIKE %s
            )
        """
        search_value = f"%{search}%"
        params.extend([search_value, search_value, search_value])

    if category:
        query += " AND items.category = %s"
        params.append(category)

    if item_type in ['lost', 'found']:
        query += " AND items.item_type = %s"
        params.append(item_type)

    query += " ORDER BY items.created_at DESC"

    cursor.execute(query, tuple(params))
    items = cursor.fetchall()
    cursor.close()

    return render_template(
        'browse_items.html',
        items=items,
        search=search,
        selected_category=category,
        selected_type=item_type
    )


# Item details
@app.route('/item/<int:item_id>')
def item_details(item_id):

    cursor = mysql.connection.cursor()
    cursor.execute("""
        SELECT
            items.*,
            users.name AS reporter_name
        FROM items
        JOIN users ON items.user_id = users.id
        WHERE items.id = %s
    """, (item_id,))
    item = cursor.fetchone()
    cursor.close()

    if not item:
        flash('Item not found.')
        return redirect('/browse-items')

    return render_template('item_details.html', item=item)


# Submit a claim
@app.route('/claim/<int:item_id>', methods=['POST'])
def submit_claim(item_id):

    if 'user_id' not in session:
        flash('Please login to submit a claim.')
        return redirect('/login')

    message = request.form.get('message', '').strip()
    user_id = session['user_id']

    if not message:
        flash('Please provide identifying details.')
        return redirect(f'/item/{item_id}')

    cursor = mysql.connection.cursor()
    cursor.execute("""
        SELECT user_id, status
        FROM items
        WHERE id = %s
    """, (item_id,))
    item = cursor.fetchone()

    if not item:
        cursor.close()
        flash('Item not found.')
        return redirect('/browse-items')

    if item['user_id'] == user_id:
        cursor.close()
        flash('You cannot claim your own report.')
        return redirect(f'/item/{item_id}')

    if item['status'] != 'open':
        cursor.close()
        flash('This item is no longer available for claims.')
        return redirect(f'/item/{item_id}')

    cursor.execute("""
        INSERT INTO claims (item_id, claimant_id, message)
        VALUES (%s, %s, %s)
    """, (item_id, user_id, message))

    mysql.connection.commit()
    cursor.close()

    flash('Your claim has been submitted successfully!')
    return redirect('/my-claims')


# My claims
@app.route('/my-claims')
def my_claims():

    if 'user_id' not in session:
        return redirect('/login')

    cursor = mysql.connection.cursor()
    cursor.execute("""
        SELECT
            claims.id AS claim_id,
            claims.message,
            claims.status AS claim_status,
            claims.created_at,
            items.id AS item_id,
            items.title,
            items.location,
            items.image_url
        FROM claims
        JOIN items ON claims.item_id = items.id
        WHERE claims.claimant_id = %s
        ORDER BY claims.created_at DESC
    """, (session['user_id'],))
    claims = cursor.fetchall()
    cursor.close()

    return render_template('my_claims.html', claims=claims)


# Claims received on your reported items
@app.route('/received-claims')
def received_claims():

    if 'user_id' not in session:
        return redirect('/login')

    cursor = mysql.connection.cursor()

    if session.get('user_role') == 'admin':
        cursor.execute("""
            SELECT
                claims.id AS claim_id,
                claims.message,
                claims.status AS claim_status,
                claims.created_at,
                items.id AS item_id,
                items.title,
                items.item_type,
                items.image_url,
                items.location,
                users.name AS claimant_name,
                users.email AS claimant_email
            FROM claims
            JOIN items ON claims.item_id = items.id
            JOIN users ON claims.claimant_id = users.id
            ORDER BY claims.created_at DESC
        """)
    else:
        cursor.execute("""
            SELECT
                claims.id AS claim_id,
                claims.message,
                claims.status AS claim_status,
                claims.created_at,
                items.id AS item_id,
                items.title,
                items.item_type,
                items.image_url,
                items.location,
                users.name AS claimant_name,
                users.email AS claimant_email
            FROM claims
            JOIN items ON claims.item_id = items.id
            JOIN users ON claims.claimant_id = users.id
            WHERE items.user_id = %s
            ORDER BY claims.created_at DESC
        """, (session['user_id'],))

    claims = cursor.fetchall()
    cursor.close()

    return render_template('received_claims.html', claims=claims)


# Approve or reject a claim
@app.route('/manage-claim/<int:claim_id>', methods=['POST'])
def manage_claim(claim_id):

    if 'user_id' not in session:
        flash('Please login first.')
        return redirect('/login')

    action = request.form.get('action', '').strip()
    if action not in ['approve', 'reject']:
        flash('Invalid claim action.')
        return redirect('/received-claims')

    cursor = mysql.connection.cursor()
    cursor.execute("""
        SELECT
            claims.id AS claim_id,
            claims.status AS claim_status,
            claims.item_id,
            items.user_id AS reporter_id
        FROM claims
        JOIN items ON claims.item_id = items.id
        WHERE claims.id = %s
    """, (claim_id,))
    claim = cursor.fetchone()

    if not claim:
        cursor.close()
        flash('Claim not found.')
        return redirect('/received-claims')

    if (
        session.get('user_role') != 'admin'
        and claim['reporter_id'] != session['user_id']
    ):
        cursor.close()
        flash('You are not authorized to manage this claim.')
        return redirect('/received-claims')

    if claim['claim_status'] != 'pending':
        cursor.close()
        flash('This claim has already been processed.')
        return redirect('/received-claims')

    if action == 'approve':
        cursor.execute("""
            UPDATE claims
            SET status = 'approved'
            WHERE id = %s
        """, (claim_id,))

        cursor.execute("""
            UPDATE claims
            SET status = 'rejected'
            WHERE item_id = %s
              AND status = 'pending'
              AND id != %s
        """, (claim['item_id'], claim_id))

        cursor.execute("""
            UPDATE items
            SET status = 'returned'
            WHERE id = %s
        """, (claim['item_id'],))

        flash('Claim approved successfully.')
    else:
        cursor.execute("""
            UPDATE claims
            SET status = 'rejected'
            WHERE id = %s
        """, (claim_id,))
        flash('Claim rejected.')

    mysql.connection.commit()
    cursor.close()

    return redirect('/received-claims')


# Admin dashboard
@app.route('/admin-dashboard')
def admin_dashboard():
    access = admin_required()
    if access:
        return access

    cursor = mysql.connection.cursor()

    cursor.execute("SELECT COUNT(*) AS total FROM users")
    total_users = cursor.fetchone()['total']

    cursor.execute("""
        SELECT COUNT(*) AS total
        FROM items
        WHERE item_type = 'lost'
    """)
    total_lost = cursor.fetchone()['total']

    cursor.execute("""
        SELECT COUNT(*) AS total
        FROM items
        WHERE item_type = 'found'
    """)
    total_found = cursor.fetchone()['total']

    cursor.execute("SELECT COUNT(*) AS total FROM claims")
    total_claims = cursor.fetchone()['total']

    cursor.execute("""
        SELECT COUNT(*) AS total
        FROM claims
        WHERE status = 'pending'
    """)
    pending_claims = cursor.fetchone()['total']

    cursor.execute("""
        SELECT COUNT(*) AS total
        FROM claims
        WHERE status = 'approved'
    """)
    approved_claims = cursor.fetchone()['total']

    cursor.execute("""
        SELECT COUNT(*) AS total
        FROM claims
        WHERE status = 'rejected'
    """)
    rejected_claims = cursor.fetchone()['total']

    cursor.execute("""
        SELECT COUNT(*) AS total
        FROM items
        WHERE status = 'returned'
    """)
    returned_items = cursor.fetchone()['total']

    cursor.execute("""
        SELECT id, name, email, role, created_at
        FROM users
        ORDER BY created_at DESC
        LIMIT 10
    """)
    users = cursor.fetchall()

    cursor.execute("""
        SELECT
            items.id,
            items.title,
            items.category,
            items.item_type,
            items.status,
            items.location,
            users.name AS reporter_name
        FROM items
        JOIN users ON items.user_id = users.id
        ORDER BY items.created_at DESC
        LIMIT 10
    """)
    items = cursor.fetchall()

    cursor.execute("""
        SELECT
            claims.id,
            claims.status,
            claims.created_at,
            claims.item_id,
            items.title,
            users.name AS claimant_name
        FROM claims
        JOIN items ON claims.item_id = items.id
        JOIN users ON claims.claimant_id = users.id
        ORDER BY claims.created_at DESC
        LIMIT 10
    """)
    claims = cursor.fetchall()
    cursor.close()

    return render_template(
        'admin_dashboard.html',
        admin_name=session['user_name'],
        total_users=total_users,
        total_lost=total_lost,
        total_found=total_found,
        total_claims=total_claims,
        pending_claims=pending_claims,
        approved_claims=approved_claims,
        rejected_claims=rejected_claims,
        returned_items=returned_items,
        users=users,
        items=items,
        claims=claims
    )


# Admin: User Management
@app.route('/admin/users', methods=['GET', 'POST'])
def admin_users():

    access = admin_required()
    if access:
        return access

    cursor = mysql.connection.cursor()

    if request.method == 'POST':
        user_id = request.form.get('user_id', type=int)
        new_role = request.form.get('role', '').strip()

        if not user_id or new_role not in ['student', 'admin']:
            cursor.close()
            flash('Invalid user or role.')
            return redirect('/admin/users')

        if user_id == session['user_id']:
            cursor.close()
            flash('You cannot change your own administrator role.')
            return redirect('/admin/users')

        cursor.execute("SELECT id FROM users WHERE id = %s", (user_id,))
        target_user = cursor.fetchone()

        if not target_user:
            cursor.close()
            flash('User not found.')
            return redirect('/admin/users')

        cursor.execute(
            "UPDATE users SET role = %s WHERE id = %s",
            (new_role, user_id)
        )
        mysql.connection.commit()
        cursor.close()

        flash('User role updated successfully.')
        return redirect('/admin/users')

    search = request.args.get('q', '').strip()
    if search:
        search_value = f"%{search}%"
        cursor.execute("""
            SELECT id, name, email, role, created_at
            FROM users
            WHERE name LIKE %s OR email LIKE %s
            ORDER BY created_at DESC
        """, (search_value, search_value))
    else:
        cursor.execute("""
            SELECT id, name, email, role, created_at
            FROM users
            ORDER BY created_at DESC
        """)

    users = cursor.fetchall()
    cursor.close()

    return render_template(
        'admin_users.html',
        users=users,
        search=search
    )


# Admin: Item Management
@app.route('/admin/items')
def admin_items():

    access = admin_required()
    if access:
        return access

    search = request.args.get('q', '').strip()
    item_type = request.args.get('type', '').strip()
    status = request.args.get('status', '').strip()

    cursor = mysql.connection.cursor()
    query = """
        SELECT
            items.id,
            items.title,
            items.category,
            items.item_type,
            items.location,
            items.status,
            items.image_url,
            users.name AS reporter_name
        FROM items
        JOIN users ON items.user_id = users.id
        WHERE 1 = 1
    """
    params = []

    if search:
        query += """
            AND (
                items.title LIKE %s
                OR items.location LIKE %s
                OR users.name LIKE %s
            )
        """
        search_value = f"%{search}%"
        params.extend([search_value, search_value, search_value])

    if item_type in ['lost', 'found']:
        query += " AND items.item_type = %s"
        params.append(item_type)

    if status in ['open', 'claimed', 'returned']:
        query += " AND items.status = %s"
        params.append(status)

    query += " ORDER BY items.created_at DESC"
    cursor.execute(query, tuple(params))
    items = cursor.fetchall()
    cursor.close()

    return render_template(
        'admin_items.html',
        items=items,
        search=search,
        selected_type=item_type,
        selected_status=status
    )


@app.route('/admin/items/<int:item_id>/manage', methods=['POST'])
def manage_admin_item(item_id):

    access = admin_required()
    if access:
        return access

    action = request.form.get('action', '').strip()
    cursor = mysql.connection.cursor()

    cursor.execute("SELECT id, status, image_url FROM items WHERE id = %s", (item_id,))
    item = cursor.fetchone()

    if not item:
        cursor.close()
        flash('Item not found.')
        return redirect('/admin/items')

    if action == 'returned':
        cursor.execute(
            "UPDATE items SET status = 'returned' WHERE id = %s",
            (item_id,)
        )
        flash('Item marked as returned.')
    elif action == 'reopen':
        cursor.execute(
            "UPDATE items SET status = 'open' WHERE id = %s",
            (item_id,)
        )
        flash('Item reopened.')
    elif action == 'delete':
        cursor.execute("DELETE FROM claims WHERE item_id = %s", (item_id,))
        cursor.execute("DELETE FROM items WHERE id = %s", (item_id,))
        if item['image_url']:
            image_url = item['image_url']
            if S3_BUCKET_NAME and image_url.startswith('http'):
                s3_key = '/'.join(image_url.split('/')[-2:])
                s3.delete_object(Bucket=S3_BUCKET_NAME, Key=s3_key)
            else:
                image_path = os.path.join(
                    app.config['UPLOAD_FOLDER'],
                    os.path.basename(image_url)
                )
                if os.path.isfile(image_path):
                    os.remove(image_path)
        flash('Item and its claims deleted.')
    else:
        cursor.close()
        flash('Invalid item action.')
        return redirect('/admin/items')

    mysql.connection.commit()
    cursor.close()
    return redirect('/admin/items')


# Student Profile
@app.route('/profile', methods=['GET', 'POST'])
def profile():

    if 'user_id' not in session:
        return redirect('/login')

    user_id = session['user_id']
    cursor = mysql.connection.cursor()

    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        email = request.form.get('email', '').strip().lower()

        if not name or not email:
            cursor.close()
            flash('Name and email are required.')
            return redirect('/profile')

        cursor.execute("""
            SELECT id FROM users
            WHERE email = %s AND id != %s
        """, (email, user_id))

        if cursor.fetchone():
            cursor.close()
            flash('This email is already registered.')
            return redirect('/profile')

        cursor.execute("""
            UPDATE users
            SET name = %s, email = %s
            WHERE id = %s
        """, (name, email, user_id))
        mysql.connection.commit()
        session['user_name'] = name
        cursor.close()

        flash('Your profile has been updated.')
        return redirect('/profile')

    cursor.execute("""
        SELECT id, name, email, role, created_at
        FROM users
        WHERE id = %s
    """, (user_id,))
    user = cursor.fetchone()

    if not user:
        cursor.close()
        session.clear()
        return redirect('/login')

    cursor.execute(
        "SELECT COUNT(*) AS total FROM items WHERE user_id = %s",
        (user_id,)
    )
    my_reports = cursor.fetchone()['total']

    cursor.execute(
        "SELECT COUNT(*) AS total FROM claims WHERE claimant_id = %s",
        (user_id,)
    )
    my_claims_count = cursor.fetchone()['total']
    cursor.close()

    return render_template(
        'profile.html',
        user=user,
        my_reports=my_reports,
        my_claims_count=my_claims_count
    )


# Change account password
@app.route('/change-password', methods=['POST'])
def change_password():

    if 'user_id' not in session:
        return redirect('/login')

    current_password = request.form.get('current_password', '')
    new_password = request.form.get('new_password', '')
    confirm_password = request.form.get('confirm_password', '')

    if not current_password or not new_password or not confirm_password:
        flash('Please complete all password fields.')
        return redirect('/profile')

    if new_password != confirm_password:
        flash('New passwords do not match.')
        return redirect('/profile')

    if len(new_password) < 8:
        flash('New password must be at least 8 characters.')
        return redirect('/profile')

    cursor = mysql.connection.cursor()
    cursor.execute(
        "SELECT password FROM users WHERE id = %s",
        (session['user_id'],)
    )
    user = cursor.fetchone()

    if not user or not check_password_hash(user['password'], current_password):
        cursor.close()
        flash('Current password is incorrect.')
        return redirect('/profile')

    cursor.execute(
        "UPDATE users SET password = %s WHERE id = %s",
        (generate_password_hash(new_password), session['user_id'])
    )
    mysql.connection.commit()
    cursor.close()

    flash('Your password has been updated.')
    return redirect('/profile')


@app.errorhandler(403)
def forbidden(error):
    return render_template('errors/403.html'), 403


@app.errorhandler(404)
def page_not_found(error):
    return render_template('errors/404.html'), 404


@app.errorhandler(413)
def request_too_large(error):
    flash('The uploaded file is too large. Maximum size is 5 MB.')
    return redirect(request.referrer or '/'), 413


if __name__ == '__main__':
    debug_mode = os.getenv('FLASK_DEBUG', 'False').lower() == 'true'
    app.run(debug=debug_mode)
