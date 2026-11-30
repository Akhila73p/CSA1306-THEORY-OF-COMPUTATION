from flask import Blueprint, request, jsonify, session, current_app
from automata import OrderWorkflowFA

workflow_bp = Blueprint('workflow', __name__, url_prefix='/api/workflow')

@workflow_bp.route('/states', methods=['GET', 'OPTIONS'])
def get_states():
    if request.method == 'OPTIONS':
        return jsonify({}), 200

    spec = OrderWorkflowFA.get_specification()
    states_list = [
        {
            'state': key,
            'label': meta['label'],
            'description': meta['description'],
            'icon': meta['icon'],
            'badge_color': meta['badge_color'],
            'is_initial': meta['is_initial'],
            'is_terminal': meta['is_terminal'],
            'transitions': OrderWorkflowFA.STATE_TRANSITIONS.get(key, [])
        }
        for key, meta in spec['states'].items()
    ]

    return jsonify({
        'success': True,
        'states': states_list,
        'transitions': OrderWorkflowFA.STATE_TRANSITIONS,
        'initial_state': OrderWorkflowFA.INITIAL_STATE,
        'final_states': list(OrderWorkflowFA.FINAL_STATES),
        'specification': spec
    }), 200


@workflow_bp.route('/matrix', methods=['GET', 'OPTIONS'])
def get_matrix():
    if request.method == 'OPTIONS':
        return jsonify({}), 200

    return jsonify({
        'success': True,
        'specification': OrderWorkflowFA.get_specification()
    }), 200


@workflow_bp.route('/validate', methods=['POST', 'OPTIONS'])
def validate_transition():
    if request.method == 'OPTIONS':
        return jsonify({}), 200

    data = request.get_json(silent=True) or request.form.to_dict() or {}
    from_state = (data.get('from_state') or '').strip().lower()
    to_state = (data.get('to_state') or '').strip().lower()
    order_id = (data.get('order_id') or '').strip().upper()

    is_valid, error_code, message, event = OrderWorkflowFA.validate_transition(from_state, to_state)

    # Log exception to workflow_exceptions table if invalid
    if not is_valid:
        user_id = session.get('user_id')
        db = None
        try:
            db = current_app.get_db()
            with db.cursor() as cursor:
                cursor.execute(
                    '''INSERT INTO workflow_exceptions (order_id, from_state, to_state, error_message, user_id)
                       VALUES (%s, %s, %s, %s, %s)''',
                    (order_id or 'CHAOS-TEST', from_state, to_state, message, user_id)
                )
                db.commit()
        except Exception:
            if db:
                db.rollback()
        finally:
            if db:
                db.close()

    return jsonify({
        'success': True,
        'valid': is_valid,
        'error_code': error_code,
        'message': message,
        'event': event,
        'from_state': from_state,
        'to_state': to_state,
        'order_id': order_id or None
    }), 200


@workflow_bp.route('/exceptions', methods=['GET', 'OPTIONS'])
def get_exceptions():
    if request.method == 'OPTIONS':
        return jsonify({}), 200

    limit = request.args.get('limit', 50, type=int)
    db = None
    try:
        db = current_app.get_db()
        with db.cursor() as cursor:
            cursor.execute(
                '''SELECT id, order_id, from_state, to_state, error_message, user_id, created_at
                   FROM workflow_exceptions
                   ORDER BY created_at DESC
                   LIMIT %s''',
                (limit,)
            )
            exceptions = cursor.fetchall()

        return jsonify({
            'success': True,
            'exceptions': exceptions,
            'count': len(exceptions)
        }), 200
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500
    finally:
        if db:
            db.close()


@workflow_bp.route('/test-sequence', methods=['POST', 'OPTIONS'])
def test_sequence():
    if request.method == 'OPTIONS':
        return jsonify({}), 200

    data = request.get_json(silent=True) or request.form.to_dict() or {}
    states = data.get('states')

    if isinstance(states, str):
        # Support comma or arrow-separated string e.g. "placed -> payment_verified -> confirmed"
        states = [s.strip().lower() for s in states.replace('->', ',').replace('>', ',').split(',') if s.strip()]

    if not states or not isinstance(states, list):
        return jsonify({'success': False, 'message': 'states must be a list of state strings'}), 400

    result = OrderWorkflowFA.validate_sequence(states)
    return jsonify({
        'success': True,
        'result': result
    }), 200
