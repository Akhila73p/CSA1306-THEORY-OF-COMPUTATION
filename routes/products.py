import random
from flask import Blueprint, request, jsonify, session, current_app

products_bp = Blueprint('products', __name__, url_prefix='/api/products')


def generate_product_id():
    return 'PROD-' + ''.join([str(random.randint(0, 9)) for _ in range(6)])


@products_bp.route('', methods=['GET', 'OPTIONS'])
@products_bp.route('/', methods=['GET', 'OPTIONS'])
def list_products():
    if request.method == 'OPTIONS':
        return jsonify({}), 200

    db = None
    try:
        db = current_app.get_db()
        with db.cursor() as cursor:
            cursor.execute('SELECT * FROM products ORDER BY created_at DESC')
            products = cursor.fetchall()

        for p in products:
            if p.get('price') is not None:
                p['price'] = float(p['price'])

        return jsonify({'success': True, 'products': products}), 200
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500
    finally:
        if db:
            db.close()


@products_bp.route('', methods=['POST'])
@products_bp.route('/', methods=['POST'])
def create_product():
    if 'user_id' not in session:
        return jsonify({'success': False, 'message': 'Not authenticated'}), 401

    data = request.get_json() or request.form
    name = data.get('name', '').strip()
    category = data.get('category', '').strip()
    description = data.get('description', '').strip()
    price = data.get('price')
    stock_quantity = data.get('stock_quantity', 0)
    image_url = data.get('image_url', '').strip()

    if not name or price is None:
        return jsonify({'success': False, 'message': 'name and price are required'}), 400

    try:
        price = float(price)
        stock_quantity = int(stock_quantity)
    except (ValueError, TypeError):
        return jsonify({'success': False, 'message': 'Invalid price or stock_quantity'}), 400

    db = None
    try:
        db = current_app.get_db()
        with db.cursor() as cursor:
            product_id = generate_product_id()
            cursor.execute(
                '''INSERT INTO products (product_id, name, category, description, price, stock_quantity, image_url)
                   VALUES (%s, %s, %s, %s, %s, %s, %s)''',
                (product_id, name, category or None, description or None, price, stock_quantity, image_url or None)
            )
            db.commit()
            new_id = cursor.lastrowid

        return jsonify({
            'success': True,
            'product': {
                'id': new_id,
                'product_id': product_id,
                'name': name,
                'category': category,
                'description': description,
                'price': price,
                'stock_quantity': stock_quantity,
                'image_url': image_url
            }
        }), 201
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500
    finally:
        if db:
            db.close()


@products_bp.route('/<int:product_id>', methods=['PUT', 'OPTIONS'])
def update_product(product_id):
    if request.method == 'OPTIONS':
        return jsonify({}), 200

    if 'user_id' not in session:
        return jsonify({'success': False, 'message': 'Not authenticated'}), 401

    data = request.get_json() or request.form

    db = None
    try:
        db = current_app.get_db()
        with db.cursor() as cursor:
            cursor.execute('SELECT id FROM products WHERE id = %s', (product_id,))
            if not cursor.fetchone():
                return jsonify({'success': False, 'message': 'Product not found'}), 404

            fields = []
            values = []
            for field in ['name', 'category', 'description', 'price', 'stock_quantity', 'image_url']:
                if field in data:
                    fields.append(f'{field} = %s')
                    val = data[field]
                    if field == 'price':
                        val = float(val)
                    elif field == 'stock_quantity':
                        val = int(val)
                    values.append(val)

            if not fields:
                return jsonify({'success': False, 'message': 'No fields to update'}), 400

            values.append(product_id)
            cursor.execute(f'UPDATE products SET {", ".join(fields)} WHERE id = %s', values)
            db.commit()

        return jsonify({'success': True, 'message': 'Product updated'}), 200
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500
    finally:
        if db:
            db.close()


@products_bp.route('/<int:product_id>', methods=['DELETE', 'OPTIONS'])
def delete_product(product_id):
    if request.method == 'OPTIONS':
        return jsonify({}), 200

    if 'user_id' not in session:
        return jsonify({'success': False, 'message': 'Not authenticated'}), 401

    db = None
    try:
        db = current_app.get_db()
        with db.cursor() as cursor:
            cursor.execute('SELECT id FROM products WHERE id = %s', (product_id,))
            if not cursor.fetchone():
                return jsonify({'success': False, 'message': 'Product not found'}), 404

            cursor.execute('DELETE FROM products WHERE id = %s', (product_id,))
            db.commit()

        return jsonify({'success': True, 'message': 'Product deleted'}), 200
    except Exception as e:
        return jsonify({'success': False, 'message': str(e)}), 500
    finally:
        if db:
            db.close()
