from flask import Blueprint, request, jsonify, session, current_app
from datetime import datetime, timedelta

analytics_bp = Blueprint('analytics', __name__, url_prefix='/api/analytics')

@analytics_bp.route('', methods=['GET', 'OPTIONS'])
@analytics_bp.route('/', methods=['GET', 'OPTIONS'])
def get_analytics():
    if request.method == 'OPTIONS':
        return jsonify({}), 200

    if 'user_id' not in session:
        return jsonify({'success': False, 'message': 'Not authenticated'}), 401

    user_id = session['user_id']
    db = None
    try:
        db = current_app.get_db()
        with db.cursor() as cursor:
            # Total orders
            cursor.execute('SELECT COUNT(*) AS total FROM orders WHERE user_id = %s', (user_id,))
            total_orders = cursor.fetchone()['total']

            # Delivered orders
            cursor.execute(
                "SELECT COUNT(*) AS total FROM orders WHERE user_id = %s AND status = 'delivered'",
                (user_id,)
            )
            delivered_orders = cursor.fetchone()['total']

            # Workflow exceptions count
            cursor.execute(
                'SELECT COUNT(*) AS total FROM workflow_exceptions WHERE user_id = %s',
                (user_id,)
            )
            exception_count = cursor.fetchone()['total']

            # Total revenue
            cursor.execute(
                "SELECT COALESCE(SUM(total_amount), 0) AS revenue FROM orders WHERE user_id = %s AND status != 'cancelled'",
                (user_id,)
            )
            rev_row = cursor.fetchone()
            total_revenue = round(float(rev_row['revenue'] if rev_row else 0), 2)

            # Success rate calculation
            success_rate = round((delivered_orders / total_orders * 100), 1) if total_orders > 0 else 0.0

            # Status distribution: transform into dictionary { 'placed': count, ... }
            cursor.execute(
                'SELECT status, COUNT(*) AS count FROM orders WHERE user_id = %s GROUP BY status',
                (user_id,)
            )
            status_rows = cursor.fetchall()

            status_distribution = {
                'placed': 0,
                'payment_verified': 0,
                'confirmed': 0,
                'processing': 0,
                'shipped': 0,
                'delivered': 0,
                'cancelled': 0
            }
            for row in status_rows:
                status_distribution[row['status']] = row['count']

            # Monthly trends: calculate past 6 months
            cutoff_date = (datetime.now() - timedelta(days=180)).strftime('%Y-%m-%d')
            cursor.execute(
                '''SELECT substr(created_at, 1, 7) AS month, COUNT(*) AS count
                   FROM orders
                   WHERE user_id = %s AND created_at >= %s
                   GROUP BY substr(created_at, 1, 7)
                   ORDER BY month ASC''',
                (user_id, cutoff_date)
            )
            monthly_rows = cursor.fetchall()

            monthly_trends = {}
            for r in monthly_rows:
                m_str = r['month']
                cnt = r['count']
                monthly_trends[m_str] = cnt
                # Also format as 'Nov 26' style
                try:
                    dt = datetime.strptime(m_str, '%Y-%m')
                    label_key = dt.strftime('%b %y')
                    monthly_trends[label_key] = cnt
                except Exception:
                    pass

            # Recent activity (status history for user's orders)
            cursor.execute(
                '''SELECT osh.order_id, osh.status, osh.notes, osh.changed_at
                   FROM order_status_history osh
                   INNER JOIN orders o ON osh.order_id = o.order_id
                   WHERE o.user_id = %s
                   ORDER BY osh.changed_at DESC
                   LIMIT 10''',
                (user_id,)
            )
            recent_activity = cursor.fetchall()

            # Workflow exceptions list
            cursor.execute(
                '''SELECT id, order_id, from_state, to_state, error_message, created_at
                   FROM workflow_exceptions
                   WHERE user_id = %s OR user_id IS NULL
                   ORDER BY created_at DESC
                   LIMIT 20''',
                (user_id,)
            )
            exceptions_list = cursor.fetchall()

            # Top ordered products for user
            cursor.execute(
                '''SELECT COALESCE(product_name, 'Unknown') AS product_name, SUM(quantity) AS total_qty, COUNT(*) AS order_count
                   FROM orders
                   WHERE user_id = %s
                   GROUP BY product_name
                   ORDER BY total_qty DESC
                   LIMIT 5''',
                (user_id,)
            )
            top_products = cursor.fetchall()

        analytics_data = {
            'total_orders': total_orders,
            'delivered_orders': delivered_orders,
            'workflow_exceptions': exception_count,
            'total_revenue': total_revenue,
            'success_rate': success_rate,
            'status_distribution': status_distribution,
            'status_distribution_list': status_rows,
            'monthly_trends': monthly_trends,
            'recent_activity': recent_activity,
            'top_products': top_products,
            'exceptions': exceptions_list,
            'workflow_exceptions_list': exceptions_list
        }

        # Return both top-level and nested 'analytics' for maximum compatibility
        return jsonify({
            'success': True,
            **analytics_data,
            'analytics': analytics_data
        }), 200
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500
    finally:
        if db:
            db.close()
