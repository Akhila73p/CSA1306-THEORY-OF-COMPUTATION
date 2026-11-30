import random
import string
from flask import Blueprint, request, jsonify, session, current_app
from automata import OrderWorkflowFA

orders_bp = Blueprint('orders', __name__, url_prefix='/api/orders')

def generate_order_id():
    chars = string.ascii_uppercase + string.digits
    return 'ORD-' + ''.join(random.choices(chars, k=8))


@orders_bp.route('', methods=['POST'])
@orders_bp.route('/place', methods=['POST', 'OPTIONS'])
def place_order():
    if request.method == 'OPTIONS':
        return jsonify({}), 200

    if 'user_id' not in session:
        return jsonify({'success': False, 'message': 'Not authenticated'}), 401

    data = request.get_json(silent=True) or request.form.to_dict() or {}
    product_id = data.get('product_id')
    quantity = data.get('quantity')
    shipping_address = data.get('shipping_address', '').strip()
    payment_method = data.get('payment_method', '').strip()

    if not product_id or not quantity:
        return jsonify({'success': False, 'message': 'product_id and quantity are required'}), 400

    try:
        quantity = int(quantity)
        if quantity <= 0:
            raise ValueError
    except (ValueError, TypeError):
        return jsonify({'success': False, 'message': 'quantity must be a positive integer'}), 400

    db = None
    try:
        db = current_app.get_db()
        with db.cursor() as cursor:
            cursor.execute('SELECT * FROM products WHERE id = %s', (product_id,))
            product = cursor.fetchone()

            if not product:
                return jsonify({'success': False, 'message': 'Product not found'}), 404

            if product['stock_quantity'] < quantity:
                return jsonify({'success': False, 'message': f"Insufficient stock. Available: {product['stock_quantity']}"}), 400

            total_amount = round(float(product['price']) * quantity, 2)
            order_id = generate_order_id()

            # Deduct stock
            cursor.execute(
                'UPDATE products SET stock_quantity = stock_quantity - %s WHERE id = %s',
                (quantity, product_id)
            )

            customer_name = data.get('customer_name') or session.get('user_name', '')
            customer_email = data.get('customer_email') or session.get('user_email', '')
            customer_phone = data.get('customer_phone') or ''

            # Insert order into initial DFA state 'placed' (q0)
            cursor.execute(
                '''INSERT INTO orders (order_id, user_id, customer_name, customer_email, customer_phone,
                                       product_id, product_name, quantity, total_amount, status, shipping_address, payment_method)
                   VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)''',
                (order_id, session.get('user_id'), customer_name, customer_email, customer_phone,
                 product_id, product['name'], quantity, total_amount, OrderWorkflowFA.INITIAL_STATE,
                 shipping_address or '', payment_method or 'Online Payment')
            )

            # Insert initial status history
            cursor.execute(
                'INSERT INTO order_status_history (order_id, status, notes) VALUES (%s, %s, %s)',
                (order_id, OrderWorkflowFA.INITIAL_STATE, f"Order created in initial state '{OrderWorkflowFA.INITIAL_STATE}' (q0)")
            )

            db.commit()

        return jsonify({
            'success': True,
            'order_id': order_id,
            'total_amount': total_amount,
            'status': OrderWorkflowFA.INITIAL_STATE,
            'message': f"Order {order_id} successfully created in initial state '{OrderWorkflowFA.INITIAL_STATE}'"
        }), 201
    except Exception as e:
        if db:
            db.rollback()
        return jsonify({'success': False, 'message': str(e)}), 500
    finally:
        if db:
            db.close()


@orders_bp.route('/my', methods=['GET', 'OPTIONS'])
def my_orders():
    if request.method == 'OPTIONS':
        return jsonify({}), 200

    if 'user_id' not in session:
        return jsonify({'success': False, 'message': 'Not authenticated'}), 401

    db = None
    try:
        db = current_app.get_db()
        with db.cursor() as cursor:
            cursor.execute(
                '''SELECT o.*, COALESCE(o.product_name, p.name) AS product_name, p.product_id AS product_code,
                          p.price AS unit_price, p.image_url
                   FROM orders o
                   LEFT JOIN products p ON o.product_id = p.id
                   WHERE o.user_id = %s OR o.user_id IS NULL
                   ORDER BY o.created_at DESC''',
                (session['user_id'],)
            )
            orders = cursor.fetchall()

        # Convert Decimal/float for JSON serialization
        for order in orders:
            if order.get('total_amount') is not None:
                order['total_amount'] = float(order['total_amount'])
            if order.get('unit_price') is not None:
                order['unit_price'] = float(order['unit_price'])
            order['allowed_transitions'] = OrderWorkflowFA.STATE_TRANSITIONS.get(order.get('status'), [])

        return jsonify({'success': True, 'orders': orders}), 200
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500
    finally:
        if db:
            db.close()


@orders_bp.route('/track/<order_id>', methods=['GET', 'OPTIONS'])
def track_order(order_id):
    if request.method == 'OPTIONS':
        return jsonify({}), 200

    order_id = order_id.strip().upper()
    db = None
    try:
        db = current_app.get_db()
        with db.cursor() as cursor:
            cursor.execute(
                '''SELECT o.*, COALESCE(o.product_name, p.name) AS product_name, p.product_id AS product_code, p.image_url
                   FROM orders o
                   LEFT JOIN products p ON o.product_id = p.id
                   WHERE o.order_id = %s''',
                (order_id,)
            )
            order = cursor.fetchone()

            if not order:
                return jsonify({'success': False, 'message': f"Order '{order_id}' not found"}), 404

            if order.get('total_amount') is not None:
                order['total_amount'] = float(order['total_amount'])

            cursor.execute(
                'SELECT * FROM order_status_history WHERE order_id = %s ORDER BY changed_at ASC',
                (order_id,)
            )
            history = cursor.fetchall()

        order['allowed_transitions'] = OrderWorkflowFA.STATE_TRANSITIONS.get(order.get('status'), [])
        order['is_terminal'] = order.get('status') in OrderWorkflowFA.FINAL_STATES

        return jsonify({
            'success': True,
            'order': order,
            'history': history,
            'allowed_transitions': order['allowed_transitions']
        }), 200
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500
    finally:
        if db:
            db.close()


@orders_bp.route('/<order_id>/allowed-transitions', methods=['GET', 'OPTIONS'])
def get_allowed_transitions(order_id):
    if request.method == 'OPTIONS':
        return jsonify({}), 200

    order_id = order_id.strip().upper()
    db = None
    try:
        db = current_app.get_db()
        with db.cursor() as cursor:
            cursor.execute('SELECT status FROM orders WHERE order_id = %s', (order_id,))
            order = cursor.fetchone()

            if not order:
                return jsonify({'success': False, 'message': 'Order not found'}), 404

            current_status = order['status']
            allowed = OrderWorkflowFA.STATE_TRANSITIONS.get(current_status, [])
            is_terminal = current_status in OrderWorkflowFA.FINAL_STATES

            events = OrderWorkflowFA.TRANSITION_FUNCTION.get(current_status, {})

            return jsonify({
                'success': True,
                'order_id': order_id,
                'current_status': current_status,
                'allowed_next_states': allowed,
                'transition_events': events,
                'is_terminal': is_terminal
            }), 200
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500
    finally:
        if db:
            db.close()


@orders_bp.route('/<order_id>/status', methods=['PUT', 'OPTIONS'])
def update_order_status(order_id):
    if request.method == 'OPTIONS':
        return jsonify({}), 200

    if 'user_id' not in session:
        return jsonify({'success': False, 'message': 'Not authenticated'}), 401

    order_id = order_id.strip().upper()
    data = request.get_json(silent=True) or request.form.to_dict() or {}
    new_status = (data.get('status') or '').strip().lower()
    notes = data.get('notes', '').strip()

    if not new_status:
        return jsonify({'success': False, 'message': 'status is required'}), 400

    db = None
    try:
        db = current_app.get_db()
        with db.cursor() as cursor:
            cursor.execute('SELECT * FROM orders WHERE order_id = %s', (order_id,))
            order = cursor.fetchone()

            if not order:
                return jsonify({'success': False, 'message': f"Order '{order_id}' not found"}), 404

            current_status = order['status']

            # Use FA Engine to strictly validate the transition
            is_valid, error_code, error_msg, event = OrderWorkflowFA.validate_transition(current_status, new_status)

            if not is_valid:
                # Log violation to workflow_exceptions table
                cursor.execute(
                    '''INSERT INTO workflow_exceptions (order_id, from_state, to_state, error_message, user_id)
                       VALUES (%s, %s, %s, %s, %s)''',
                    (order_id, current_status, new_status, error_msg, session.get('user_id'))
                )
                db.commit()

                return jsonify({
                    'success': False,
                    'valid': False,
                    'error_code': error_code,
                    'message': error_msg,
                    'order_id': order_id,
                    'current_status': current_status,
                    'attempted_status': new_status,
                    'allowed_next_states': OrderWorkflowFA.STATE_TRANSITIONS.get(current_status, [])
                }), 400

            # Valid transition: update order status
            cursor.execute(
                '''UPDATE orders
                   SET status = %s, updated_at = CURRENT_TIMESTAMP
                   WHERE order_id = %s''',
                (new_status, order_id)
            )

            # Record in order_status_history
            log_note = notes or f"Transition δ({current_status}, {event}) → {new_status} validated by FA"
            cursor.execute(
                'INSERT INTO order_status_history (order_id, status, notes) VALUES (%s, %s, %s)',
                (order_id, new_status, log_note)
            )
            db.commit()

        return jsonify({
            'success': True,
            'valid': True,
            'order_id': order_id,
            'status': new_status,
            'event': event,
            'message': f"Transition to '{new_status}' successfully validated and executed by Finite Automaton."
        }), 200
    except Exception as e:
        if db:
            db.rollback()
        return jsonify({'success': False, 'message': str(e)}), 500
    finally:
        if db:
            db.close()
