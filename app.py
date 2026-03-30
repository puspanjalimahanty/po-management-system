from flask import Flask, request, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_cors import CORS
from flask_jwt_extended import JWTManager, create_access_token, jwt_required
from google.oauth2 import id_token
from google.auth.transport import requests as grequests




app = Flask(__name__)
CORS(app)

app.config['JWT_SECRET_KEY'] = 'secret123'
jwt = JWTManager(app)

app.config['SQLALCHEMY_DATABASE_URI'] = 'postgresql://postgres:1234@localhost/erp_db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

# -------- MODELS --------
class Vendor(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100))
    contact = db.Column(db.String(100))
    rating = db.Column(db.Float)

class Product(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100))
    sku = db.Column(db.String(100))
    price = db.Column(db.Float)
    stock = db.Column(db.Integer)

class PurchaseOrder(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    vendor_id = db.Column(db.Integer, db.ForeignKey('vendor.id'))
    total_amount = db.Column(db.Float)
    status = db.Column(db.String(50))

# -------- CREATE TABLES --------
with app.app_context():
    db.create_all()

# -------- ROUTES --------

@jwt_required()

@app.route('/login', methods=['POST'])
def login():
    data = request.json
    username = data.get("username")
    password = data.get("password")

    if username == "admin" and password == "admin":
        token = create_access_token(identity=username)
        return jsonify(access_token=token)

    return jsonify({"error": "Invalid credentials"}), 401

@app.route('/')
def home():
    return "Flask API Running 🚀"

@app.route('/vendors', methods=['GET'])
def get_vendors():
    vendors = Vendor.query.all()
    return jsonify([{
        "id": v.id,
        "name": v.name
    } for v in vendors])

@app.route('/products', methods=['GET'])
def get_products():
    products = Product.query.all()
    return jsonify([{
        "id": p.id,
        "name": p.name,
        "price": p.price
    } for p in products])

@app.route('/create_po', methods=['POST'])
def create_po():
    data = request.json
    vendor_id = data.get('vendor_id')
    items = data.get('items', [])

    total = 0

    for item in items:
        product = db.session.get(Product, item.get('product_id'))

        if not product:
            return jsonify({"error": "Product not found"}), 400

        qty = item.get('quantity')

        if not qty or qty <= 0:
            return jsonify({"error": "Invalid quantity"}), 400

        total += product.price * int(qty)

    total = total + (total * 0.05)

    new_po = PurchaseOrder(
        vendor_id=vendor_id,
        total_amount=total,
        status="Created"
    )

    db.session.add(new_po)
    db.session.commit()

    return jsonify({"message": "PO Created", "total": total})

@app.route('/pos', methods=['GET'])
def get_pos():
    pos = PurchaseOrder.query.all()
    return jsonify([{
        "id": p.id,
        "total": p.total_amount,
        "status": p.status
    } for p in pos])


@app.route('/google-login', methods=['POST'])
def google_login():
    token = request.json.get("token")

    try:
        idinfo = id_token.verify_oauth2_token(
            token,
            grequests.Request(),
            "YOUR_CLIENT_ID"
        )

        email = idinfo['email']

        # create JWT
        access_token = create_access_token(identity=email)

        return jsonify(access_token=access_token)

    except Exception as e:
        return jsonify({"error": "Invalid Google token"}), 400

if __name__ == '__main__':
    app.run(debug=True)