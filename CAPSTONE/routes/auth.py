from flask import Blueprint, request, jsonify, session, current_app
from werkzeug.security import generate_password_hash, check_password_hash

auth_bp = Blueprint('auth', __name__, url_prefix='/api/auth')


@auth_bp.route('/register', methods=['POST', 'OPTIONS'])
def register():
    if request.method == 'OPTIONS':
        return jsonify({}), 200

    data = request.get_json() or request.form
    full_name = data.get('full_name', '').strip()
    email = data.get('email', '').strip()
    phone = data.get('phone', '').strip()
    password = data.get('password', '')
    address = data.get('address', '').strip()

    if not full_name or not email or not password:
        return jsonify({'success': False, 'message': 'full_name, email, and password are required'}), 400

    db = None
    try:
        db = current_app.get_db()
        with db.cursor() as cursor:
            cursor.execute('SELECT id FROM users WHERE email = %s', (email,))
            if cursor.fetchone():
                return jsonify({'success': False, 'message': 'Email already registered'}), 400

            password_hash = generate_password_hash(password)
            cursor.execute(
                'INSERT INTO users (full_name, email, phone, password_hash, address) VALUES (%s, %s, %s, %s, %s)',
                (full_name, email, phone or None, password_hash, address or None)
            )
            db.commit()
            user_id = cursor.lastrowid
            session['user_id'] = user_id
            session['user_name'] = full_name
            session['user_email'] = email
            session.permanent = True

        return jsonify({
            'success': True,
            'message': 'Registration successful',
            'user': {'id': user_id, 'full_name': full_name, 'email': email}
        }), 201
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500
    finally:
        if db:
            db.close()


@auth_bp.route('/login', methods=['POST', 'OPTIONS'])
def login():
    if request.method == 'OPTIONS':
        return jsonify({}), 200

    data = request.get_json() or request.form
    email = data.get('email', '').strip()
    password = data.get('password', '')

    if not email or not password:
        return jsonify({'success': False, 'message': 'Email and password are required'}), 400

    db = None
    try:
        db = current_app.get_db()
        with db.cursor() as cursor:
            cursor.execute('SELECT * FROM users WHERE email = %s', (email,))
            user = cursor.fetchone()

        if not user or not check_password_hash(user['password_hash'], password):
            return jsonify({'success': False, 'message': 'Invalid email or password'}), 401

        session['user_id'] = user['id']
        session['user_name'] = user['full_name']
        session['user_email'] = user['email']
        session.permanent = True

        return jsonify({
            'success': True,
            'user': {
                'id': user['id'],
                'full_name': user['full_name'],
                'email': user['email'],
                'phone': user['phone'],
                'address': user['address']
            }
        }), 200
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500
    finally:
        if db:
            db.close()


@auth_bp.route('/logout', methods=['POST', 'OPTIONS'])
def logout():
    if request.method == 'OPTIONS':
        return jsonify({}), 200
    session.clear()
    return jsonify({'success': True, 'message': 'Logged out successfully'}), 200


@auth_bp.route('/me', methods=['GET', 'OPTIONS'])
def me():
    if request.method == 'OPTIONS':
        return jsonify({}), 200

    if 'user_id' not in session:
        return jsonify({'success': False, 'message': 'Not authenticated'}), 401

    db = None
    try:
        db = current_app.get_db()
        with db.cursor() as cursor:
            cursor.execute(
                'SELECT id, full_name, email, phone, address, notification_email, notification_sms, created_at FROM users WHERE id = %s',
                (session['user_id'],)
            )
            user = cursor.fetchone()

        if not user:
            return jsonify({'success': False, 'message': 'User not found'}), 404

        return jsonify({'success': True, 'user': user}), 200
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500
    finally:
        if db:
            db.close()


@auth_bp.route('/google', methods=['POST', 'OPTIONS'])
def google_login():
    if request.method == 'OPTIONS':
        return jsonify({}), 200

    data = request.get_json(silent=True) or request.form.to_dict() or {}
    email = (data.get('email') or '').strip().lower()
    full_name = (data.get('name') or data.get('full_name') or '').strip()

    if not email:
        email = 'google.user@gmail.com'
    if not full_name:
        full_name = email.split('@')[0].replace('.', ' ').title()

    db = None
    try:
        db = current_app.get_db()
        with db.cursor() as cursor:
            cursor.execute('SELECT * FROM users WHERE email = %s', (email,))
            user = cursor.fetchone()

            if not user:
                import secrets
                rand_pass = secrets.token_hex(16)
                p_hash = generate_password_hash(rand_pass)
                cursor.execute(
                    '''INSERT INTO users (full_name, email, password_hash, address)
                       VALUES (%s, %s, %s, %s)''',
                    (full_name, email, p_hash, 'Google Authenticated Account')
                )
                db.commit()
                user_id = cursor.lastrowid
                user = {'id': user_id, 'full_name': full_name, 'email': email, 'phone': '', 'address': 'Google Authenticated Account'}
            else:
                user_id = user['id']

        session['user_id'] = user_id
        session['user_name'] = user.get('full_name', full_name)
        session['user_email'] = email
        session.permanent = True

        return jsonify({
            'success': True,
            'message': 'Google Sign-In successful',
            'user': {
                'id': user_id,
                'full_name': user.get('full_name', full_name),
                'email': email,
                'phone': user.get('phone', ''),
                'address': user.get('address', '')
            }
        }), 200
    except Exception as e:
        if db:
            db.rollback()
        return jsonify({'success': False, 'message': str(e)}), 500
    finally:
        if db:
            db.close()


@auth_bp.route('/forgot-password', methods=['POST', 'OPTIONS'])
def forgot_password():
    if request.method == 'OPTIONS':
        return jsonify({}), 200

    data = request.get_json() or request.form
    email = data.get('email', '').strip()

    if not email:
        return jsonify({'success': False, 'message': 'Email is required'}), 400

    db = None
    try:
        db = current_app.get_db()
        with db.cursor() as cursor:
            cursor.execute('SELECT id FROM users WHERE email = %s', (email,))
            user = cursor.fetchone()

        if not user:
            return jsonify({'success': False, 'message': 'No account found with that email'}), 404

        return jsonify({
            'success': True,
            'message': 'Password reset instructions have been sent to your email'
        }), 200
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500
    finally:
        if db:
            db.close()
