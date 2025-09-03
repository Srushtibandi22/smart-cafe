from flask import Flask, render_template, request, jsonify
import pymysql
import json
from datetime import datetime

app = Flask(__name__)

# Global variable to track latest order ID
latest_order_id = 0

# ✅ Connect to MySQL
def get_db_connection():
    return pymysql.connect(
        host='localhost',
        user='root',
        password='7337728790',  # Replace with your MySQL password
        database='smart_cafe',
        cursorclass=pymysql.cursors.DictCursor
    )

@app.route('/')
def home():
    return render_template("index.html")

@app.route('/order', methods=['POST'])
def receive_order():
    global latest_order_id

    data = request.get_json()
    order_details = data['items']
    total_price = data['total']
    table_number = data.get('table_number')

    if not table_number:
        return jsonify({"error": "Table number is missing!"}), 400

    cleaned_items = [item.replace("₹", "").replace("\u20b9", "") for item in order_details]
    now = datetime.now()
    order_date = now.date()
    order_time = now.time()
    total_items = len(cleaned_items)

    try:
        conn = get_db_connection()
        with conn.cursor() as cursor:
            query = """
                INSERT INTO orders (order_details, total_price, order_date, order_time, total_items, table_number)
                VALUES (%s, %s, %s, %s, %s, %s)
            """
            cursor.execute(query, (
                json.dumps(cleaned_items),
                total_price,
                order_date,
                order_time,
                total_items,
                table_number
            ))
            conn.commit()

            # Update latest order ID
            latest_order_id = cursor.lastrowid

        conn.close()
        return jsonify({"message": "✅ Order saved successfully!"})
    except Exception as e:
        print("Error:", e)
        return jsonify({"error": str(e)}), 500

@app.route('/dashboard')
def dashboard():
    try:
        conn = get_db_connection()
        with conn.cursor() as cursor:
            cursor.execute("SELECT * FROM orders ORDER BY id DESC")
            orders = cursor.fetchall()
            for order in orders:
                order['order_details'] = json.loads(order['order_details'])  # convert from string to list
        conn.close()
        return render_template("dashboard.html", orders=orders)
    except Exception as e:
        return f"Error: {e}"

# 🆕 Auto-refresh route for dashboard
@app.route('/api/orders')
def api_orders():
    try:
        conn = get_db_connection()
        with conn.cursor() as cursor:
            cursor.execute("SELECT * FROM orders ORDER BY id DESC")
            orders = cursor.fetchall()

            for order in orders:
                order['order_details'] = json.loads(order['order_details'])

                # Convert datetime/date/time objects to strings
                if isinstance(order['order_date'], (datetime, )):
                    order['order_date'] = order['order_date'].strftime('%Y-%m-%d')
                if isinstance(order['order_time'], (datetime, )):
                    order['order_time'] = order['order_time'].strftime('%H:%M:%S')
                else:
                    order['order_time'] = str(order['order_time'])  # Handles time/delta

        conn.close()
        return jsonify({"orders": orders})
    except Exception as e:
        return jsonify({"error": str(e)}), 500



@app.route('/bill', methods=['POST'])
def show_bill():
    data = request.get_json()
    return render_template("bill.html", 
        items=data['items'],
        total=data['total'],
        table_number=data['table_number'],
        order_date=data['order_date'],
        order_time=data['order_time']
    )

if __name__ == '__main__':
    app.run(debug=True)
