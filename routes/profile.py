from flask import Blueprint, request, jsonify, session, current_app
from werkzeug.security import generate_password_hash, check_password_hash

profile_bp = Blueprint('profile', __name__, url_prefix='/api/profile')


@profile_bp.route('', methods=['GET', 'OPTIONS'])
@profile_bp.route('/', methods=['GET', 'OPTIONS'])
def get_profile():
    if request.method == 'OPTIONS':
        return jsonify({}), 200

    if 'user_id' not in session:
        return jsonify({'success': False, 'message': 'Not authenticated'}), 401

    db = None
    try:
        db = current_app.get_db()
        with db.cursor() as cursor:
            cursor.execute(
                'SELECT id, full_name, email, phone, dob, gender, address, created_at FROM users WHERE id = %s',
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


@profile_bp.route('', methods=['PUT', 'OPTIONS'])
@profile_bp.route('/', methods=['PUT', 'OPTIONS'])
def update_profile():
    if request.method == 'OPTIONS':
        return jsonify({}), 200

    if 'user_id' not in session:
        return jsonify({'success': False, 'message': 'Not authenticated'}), 401

    data = request.get_json() or request.form

    db = None
    try:
        db = current_app.get_db()
        with db.cursor() as cursor:
            fields = []
            values = []
            for field in ['full_name', 'phone', 'address', 'dob', 'gender']:
                if field in data:
                    fields.append(f'{field} = %s')
                    values.append(data[field])

            if not fields:
                return jsonify({'success': False, 'message': 'No fields to update'}), 400

            values.append(session['user_id'])
            cursor.execute(f'UPDATE users SET {", ".join(fields)} WHERE id = %s', values)
            db.commit()

            # Update session name if full_name changed
            if 'full_name' in data:
                session['user_name'] = data['full_name']

        return jsonify({'success': True, 'message': 'Profile updated successfully'}), 200
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500
    finally:
        if db:
            db.close()


@profile_bp.route('/change-password', methods=['POST', 'OPTIONS'])
def change_password():
    if request.method == 'OPTIONS':
        return jsonify({}), 200

    if 'user_id' not in session:
        return jsonify({'success': False, 'message': 'Not authenticated'}), 401

    data = request.get_json() or request.form
    current_password = data.get('current_password', '')
    new_password = data.get('new_password', '')

    if not current_password or not new_password:
        return jsonify({'success': False, 'message': 'current_password and new_password are required'}), 400

    if len(new_password) < 6:
        return jsonify({'success': False, 'message': 'New password must be at least 6 characters'}), 400

    db = None
    try:
        db = current_app.get_db()
        with db.cursor() as cursor:
            cursor.execute('SELECT password_hash FROM users WHERE id = %s', (session['user_id'],))
            user = cursor.fetchone()

            if not user or not check_password_hash(user['password_hash'], current_password):
                return jsonify({'success': False, 'message': 'Current password is incorrect'}), 401

            new_hash = generate_password_hash(new_password)
            cursor.execute('UPDATE users SET password_hash = %s WHERE id = %s', (new_hash, session['user_id']))
            db.commit()

        return jsonify({'success': True, 'message': 'Password changed successfully'}), 200
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500
    finally:
        if db:
            db.close()


@profile_bp.route('/notifications', methods=['PUT', 'OPTIONS'])
def update_notifications():
    if request.method == 'OPTIONS':
        return jsonify({}), 200

    if 'user_id' not in session:
        return jsonify({'success': False, 'message': 'Not authenticated'}), 401

    data = request.get_json() or request.form

    notification_email = data.get('notification_email')
    notification_sms = data.get('notification_sms')

    if notification_email is None and notification_sms is None:
        return jsonify({'success': False, 'message': 'No notification settings provided'}), 400

    db = None
    try:
        db = current_app.get_db()
        with db.cursor() as cursor:
            fields = []
            values = []
            if notification_email is not None:
                fields.append('notification_email = %s')
                values.append(1 if notification_email else 0)
            if notification_sms is not None:
                fields.append('notification_sms = %s')
                values.append(1 if notification_sms else 0)

            values.append(session['user_id'])
            cursor.execute(f'UPDATE users SET {", ".join(fields)} WHERE id = %s', values)
            db.commit()

        return jsonify({'success': True, 'message': 'Notification preferences updated'}), 200
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500
    finally:
        if db:
            db.close()
