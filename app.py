import os, json, uuid, qrcode, io, base64
from datetime import datetime
from flask import (Flask, render_template, redirect, url_for, flash,
                   request, abort, jsonify, make_response)
from flask_sqlalchemy import SQLAlchemy
from flask_login import (LoginManager, UserMixin, login_user,
                         logout_user, login_required, current_user)
from flask_mail import Mail, Message
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from functools import wraps
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
app.config['SECRET_KEY']                     = os.getenv('SECRET_KEY','artnest-dev-secret-2024')
# ✅ Vercel-ready: use DATABASE_URL (e.g. a free Neon/Supabase Postgres) when set,
# fall back to local SQLite for development. Vercel Functions have no persistent
# disk, so SQLite alone would lose all data between requests/deploys.
_db_url = os.getenv('DATABASE_URL','sqlite:///artnest.db')
if _db_url.startswith('postgres://'):  # SQLAlchemy 1.4+/2.x requires postgresql://
    _db_url = _db_url.replace('postgres://','postgresql://',1)
app.config['SQLALCHEMY_DATABASE_URI']        = _db_url
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['UPLOAD_FOLDER']                  = os.path.join('static','uploads','products')
app.config['MAX_CONTENT_LENGTH']             = 16*1024*1024
app.config['MAIL_SERVER']                    = 'smtp.gmail.com'
app.config['MAIL_PORT']                      = 587
app.config['MAIL_USE_TLS']                   = True
app.config['MAIL_USERNAME']                  = os.getenv('MAIL_USERNAME','')
app.config['MAIL_PASSWORD']                  = os.getenv('MAIL_PASSWORD','')
app.config['MAIL_DEFAULT_SENDER']            = os.getenv('MAIL_DEFAULT_SENDER','noreply@artnest.in')

OWNER_UPI_ID   = os.getenv('OWNER_UPI_ID','artnest@upi')
OWNER_UPI_NAME = os.getenv('OWNER_UPI_NAME','ArtNest Shop')
OWNER_PHONE    = os.getenv('OWNER_PHONE','9999999999')
ALLOWED_EXT    = {'png','jpg','jpeg','gif','webp'}

# ✅ Vercel-ready: optional Cloudinary image storage. Vercel's filesystem is
# read-only at runtime, so uploaded product/banner images can't be saved to
# local disk there. If CLOUDINARY_URL is set, uploads go to Cloudinary instead
# and the returned https:// URL is stored directly. Locally / without
# Cloudinary configured, images still save to static/uploads/ as before.
CLOUDINARY_ENABLED = bool(os.getenv('CLOUDINARY_URL'))
if CLOUDINARY_ENABLED:
    import cloudinary, cloudinary.uploader  # only imported if actually configured

db            = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view             = 'login'
login_manager.login_message_category = 'info'
mail = Mail(app)

# ══════════════════════════════════════════════════════
#  MODELS
# ══════════════════════════════════════════════════════

class User(UserMixin,db.Model):
    id         = db.Column(db.Integer,primary_key=True)
    name       = db.Column(db.String(100),nullable=False)
    email      = db.Column(db.String(120),unique=True,nullable=False)
    password   = db.Column(db.String(200),nullable=False)
    is_admin   = db.Column(db.Boolean,default=False)
    phone      = db.Column(db.String(20))
    address    = db.Column(db.Text)
    created_at = db.Column(db.DateTime,default=datetime.utcnow)
    orders     = db.relationship('Order',  backref='customer',lazy=True)
    reviews    = db.relationship('Review', backref='author',  lazy=True)
    bookings   = db.relationship('Booking',backref='customer',lazy=True)
    wishlist   = db.relationship('Wishlist',backref='user',   lazy=True)

class Category(db.Model):
    id          = db.Column(db.Integer,primary_key=True)
    name        = db.Column(db.String(100),nullable=False)
    slug        = db.Column(db.String(100),unique=True,nullable=False)
    description = db.Column(db.Text)
    products    = db.relationship('Product',backref='category',lazy=True)

class Product(db.Model):
    id          = db.Column(db.Integer,primary_key=True)
    name        = db.Column(db.String(200),nullable=False)
    description = db.Column(db.Text,nullable=False)
    price       = db.Column(db.Float,nullable=False)
    stock       = db.Column(db.Integer,default=0)
    image       = db.Column(db.String(300),default='default.jpg')
    category_id = db.Column(db.Integer,db.ForeignKey('category.id'))
    featured    = db.Column(db.Boolean,default=False)
    is_active   = db.Column(db.Boolean,default=True)
    created_at  = db.Column(db.DateTime,default=datetime.utcnow)
    reviews     = db.relationship('Review', backref='product',lazy=True)
    wishlisted  = db.relationship('Wishlist',backref='product',lazy=True)
    @property
    def avg_rating(self):
        a=[r for r in self.reviews if r.approved]
        return round(sum(r.rating for r in a)/len(a),1) if a else 0
    @property
    def review_count(self):
        return len([r for r in self.reviews if r.approved])

class Review(db.Model):
    id                = db.Column(db.Integer,primary_key=True)
    product_id        = db.Column(db.Integer,db.ForeignKey('product.id'))
    user_id           = db.Column(db.Integer,db.ForeignKey('user.id'))
    order_id          = db.Column(db.Integer,db.ForeignKey('order.id'))
    rating            = db.Column(db.Integer,nullable=False)
    title             = db.Column(db.String(150))
    body              = db.Column(db.Text,nullable=False)
    approved          = db.Column(db.Boolean,default=False)
    verified_purchase = db.Column(db.Boolean,default=False)
    created_at        = db.Column(db.DateTime,default=datetime.utcnow)

class Order(db.Model):
    id               = db.Column(db.Integer,primary_key=True)
    order_number     = db.Column(db.String(20),unique=True,nullable=False)
    user_id          = db.Column(db.Integer,db.ForeignKey('user.id'))
    status           = db.Column(db.String(50),default='Pending Payment')
    total            = db.Column(db.Float,nullable=False)
    discount         = db.Column(db.Float,default=0)
    coupon_code      = db.Column(db.String(30))
    shipping_name    = db.Column(db.String(100))
    shipping_email   = db.Column(db.String(120))
    shipping_phone   = db.Column(db.String(20))
    shipping_address = db.Column(db.Text)
    payment_method   = db.Column(db.String(50),default='UPI')
    payment_status   = db.Column(db.String(30),default='Pending')
    upi_txn_id       = db.Column(db.String(100))
    notes            = db.Column(db.Text)
    created_at       = db.Column(db.DateTime,default=datetime.utcnow)
    items   = db.relationship('OrderItem',backref='order',lazy=True)
    reviews = db.relationship('Review',   backref='order',lazy=True)

class OrderItem(db.Model):
    id         = db.Column(db.Integer,primary_key=True)
    order_id   = db.Column(db.Integer,db.ForeignKey('order.id'))
    product_id = db.Column(db.Integer,db.ForeignKey('product.id'))
    quantity   = db.Column(db.Integer,nullable=False)
    price      = db.Column(db.Float,nullable=False)
    product    = db.relationship('Product')

class Service(db.Model):
    id          = db.Column(db.Integer,primary_key=True)
    name        = db.Column(db.String(200),nullable=False)
    slug        = db.Column(db.String(200),unique=True)
    description = db.Column(db.Text)
    price_from  = db.Column(db.Float)
    price_to    = db.Column(db.Float)
    image       = db.Column(db.String(300),default='default.jpg')
    icon        = db.Column(db.String(10),default='✨')
    is_active   = db.Column(db.Boolean,default=True)
    bookings    = db.relationship('Booking',backref='service',lazy=True)

class Booking(db.Model):
    id             = db.Column(db.Integer,primary_key=True)
    booking_number = db.Column(db.String(20),unique=True)
    service_id     = db.Column(db.Integer,db.ForeignKey('service.id'))
    user_id        = db.Column(db.Integer,db.ForeignKey('user.id'))
    customer_name  = db.Column(db.String(100))
    customer_email = db.Column(db.String(120))
    customer_phone = db.Column(db.String(20))
    event_date     = db.Column(db.String(50))
    event_location = db.Column(db.String(300))
    requirements   = db.Column(db.Text)
    status         = db.Column(db.String(30),default='Enquiry')
    advance_paid   = db.Column(db.Float,default=0)
    total_price    = db.Column(db.Float)
    payment_status = db.Column(db.String(30),default='Pending')
    upi_txn_id     = db.Column(db.String(100))
    admin_notes    = db.Column(db.Text)
    created_at     = db.Column(db.DateTime,default=datetime.utcnow)

class Banner(db.Model):
    id         = db.Column(db.Integer,primary_key=True)
    title      = db.Column(db.String(200),nullable=False)
    subtitle   = db.Column(db.String(300))
    btn_text   = db.Column(db.String(80),default='Shop Now')
    btn_link   = db.Column(db.String(300),default='/shop')
    image      = db.Column(db.String(300))
    bg_color   = db.Column(db.String(30),default='#2d1f0e')
    text_color = db.Column(db.String(30),default='#ffffff')
    is_active  = db.Column(db.Boolean,default=True)
    sort_order = db.Column(db.Integer,default=0)
    created_at = db.Column(db.DateTime,default=datetime.utcnow)

class Coupon(db.Model):
    id           = db.Column(db.Integer,primary_key=True)
    code         = db.Column(db.String(30),unique=True,nullable=False)
    discount_pct = db.Column(db.Integer,default=10)
    max_uses     = db.Column(db.Integer,default=100)
    used_count   = db.Column(db.Integer,default=0)
    is_active    = db.Column(db.Boolean,default=True)
    expires_at   = db.Column(db.String(20))

class Wishlist(db.Model):
    id         = db.Column(db.Integer,primary_key=True)
    user_id    = db.Column(db.Integer,db.ForeignKey('user.id'))
    product_id = db.Column(db.Integer,db.ForeignKey('product.id'))
    created_at = db.Column(db.DateTime,default=datetime.utcnow)

class ContactMessage(db.Model):
    id         = db.Column(db.Integer,primary_key=True)
    name       = db.Column(db.String(100))
    email      = db.Column(db.String(120))
    phone      = db.Column(db.String(20))
    subject    = db.Column(db.String(200))
    message    = db.Column(db.Text)
    replied    = db.Column(db.Boolean,default=False)
    created_at = db.Column(db.DateTime,default=datetime.utcnow)

class SiteSetting(db.Model):
    id    = db.Column(db.Integer,primary_key=True)
    key   = db.Column(db.String(100),unique=True,nullable=False)
    value = db.Column(db.Text)

@login_manager.user_loader
def load_user(uid): return User.query.get(int(uid))

# ══════════════════════════════════════════════════════
#  HELPERS
# ══════════════════════════════════════════════════════

def allowed_file(f): return '.' in f and f.rsplit('.',1)[1].lower() in ALLOWED_EXT

def save_image(file, folder='products'):
    if not (file and allowed_file(file.filename)): return None

    if CLOUDINARY_ENABLED:
        # ✅ Store the full secure URL; image_url() below passes it straight through.
        try:
            result = cloudinary.uploader.upload(file, folder=f'artnest/{folder}')
            return result.get('secure_url')
        except Exception as e:
            print('Cloudinary upload failed:', e)
            return None

    ext = file.filename.rsplit('.',1)[1].lower()
    fname = f"{uuid.uuid4().hex}.{ext}"
    upload_dir = os.path.join(app.root_path, 'static', 'uploads', folder)  # ✅ correct absolute path
    os.makedirs(upload_dir, exist_ok=True)
    file.save(os.path.join(upload_dir, fname))
    return fname

_PLACEHOLDER_IMG = ('data:image/svg+xml;utf8,'
    '<svg xmlns="http://www.w3.org/2000/svg" width="400" height="400">'
    '<rect width="400" height="400" fill="%23f0ebe3"/>'
    '<text x="50%25" y="50%25" font-family="sans-serif" font-size="20" fill="%23b8a891" '
    'text-anchor="middle" dominant-baseline="middle">No Image</text></svg>')

def image_url(image, folder='products'):
    """Template helper: works whether `image` is a Cloudinary URL or a local filename.
    ✅ FIXED: 'default.jpg' was used elsewhere as a fallback value but that file
    was never actually shipped in static/, so it rendered as a broken image."""
    if not image or image == 'default.jpg': return _PLACEHOLDER_IMG
    if image.startswith('http://') or image.startswith('https://'): return image
    return url_for('static', filename=f'uploads/{folder}/{image}')

app.jinja_env.globals['image_url'] = image_url

def get_cart():
    try:    return json.loads(request.cookies.get('cart','{}'))
    except: return {}

def cart_count(): return sum(int(v) for v in get_cart().values())

def cart_full():
    items,total=[],0
    for pid,qty in get_cart().items():
        p=Product.query.get(int(pid))
        if p:
            sub=p.price*int(qty); total+=sub
            items.append({'product':p,'qty':int(qty),'subtotal':sub})
    return items,total

def get_setting(key,default=''):
    s=SiteSetting.query.filter_by(key=key).first()
    return s.value if s else default

def set_setting(key,value):
    s=SiteSetting.query.filter_by(key=key).first()
    if s: s.value=value
    else: db.session.add(SiteSetting(key=key,value=value))
    db.session.commit()

def coupon_is_valid(coupon):
    """✅ FIXED: expires_at was stored but never enforced anywhere."""
    if not coupon or not coupon.is_active: return False
    if coupon.used_count >= coupon.max_uses: return False
    if coupon.expires_at:
        try:
            if datetime.strptime(coupon.expires_at,'%Y-%m-%d').date() < datetime.utcnow().date():
                return False
        except ValueError:
            pass
    return True

def make_upi_qr(amount,ref):
    """✅ FIXED: exact amount embedded into QR and all deep-links."""
    amt=f"{float(amount):.2f}"
    note=f"ArtNest {ref}"
    upi=(f"upi://pay?pa={OWNER_UPI_ID}"
         f"&pn={OWNER_UPI_NAME.replace(' ','%20')}"
         f"&am={amt}&cu=INR&tn={note.replace(' ','%20')}")
    qr=qrcode.QRCode(version=1,box_size=7,border=2,
                     error_correction=qrcode.constants.ERROR_CORRECT_M)
    qr.add_data(upi); qr.make(fit=True)
    img=qr.make_image(fill_color="#1a1108",back_color="white")
    buf=io.BytesIO(); img.save(buf,format='PNG')
    return base64.b64encode(buf.getvalue()).decode(), upi

app.jinja_env.globals.update(
    cart_count=cart_count,
    get_categories=lambda: Category.query.all(),
    get_services=lambda: Service.query.filter_by(is_active=True).all(),
    get_setting=get_setting,
    OWNER_UPI_ID=OWNER_UPI_ID,
    OWNER_PHONE=OWNER_PHONE,
    now=datetime.utcnow,
)

# ══════════════════════════════════════════════════════
#  EMAIL
# ══════════════════════════════════════════════════════

def _send(subject,to,template,**ctx):
    if not app.config.get('MAIL_USERNAME'): return
    try:
        msg=Message(subject=subject,recipients=[to])
        msg.html=render_template(template,**ctx)
        mail.send(msg)
    except Exception as e: print(f"Mail error: {e}")

def send_order_confirmation(o): _send(f"✅ Order {o.order_number} | ArtNest",o.shipping_email,'emails/order_confirm.html',order=o)
def send_payment_verified(o):   _send(f"💚 Payment Verified {o.order_number} | ArtNest",o.shipping_email,'emails/payment_verified.html',order=o)
def send_booking_confirmation(b): _send(f"📅 Booking {b.booking_number} | ArtNest",b.customer_email,'emails/booking_confirm.html',booking=b)

# ══════════════════════════════════════════════════════
#  PUBLIC ROUTES
# ══════════════════════════════════════════════════════

@app.route('/')
def index():
    featured=Product.query.filter_by(featured=True,is_active=True).limit(8).all()
    new_arrivals=Product.query.filter_by(is_active=True).order_by(Product.created_at.desc()).limit(8).all()
    categories=Category.query.all()
    services=Service.query.filter_by(is_active=True).all()
    recent_reviews=Review.query.filter_by(approved=True).order_by(Review.created_at.desc()).limit(6).all()
    banners=Banner.query.filter_by(is_active=True).order_by(Banner.sort_order).all()
    return render_template('index.html',featured=featured,new_arrivals=new_arrivals,
        categories=categories,services=services,recent_reviews=recent_reviews,banners=banners)

@app.route('/shop')
def shop():
    page=request.args.get('page',1,type=int)
    cat_slug=request.args.get('category'); sort=request.args.get('sort','newest'); search=request.args.get('q','')
    q=Product.query.filter_by(is_active=True)
    if cat_slug:
        cat=Category.query.filter_by(slug=cat_slug).first()
        if cat: q=q.filter_by(category_id=cat.id)
    if search: q=q.filter(Product.name.ilike(f'%{search}%'))
    if sort=='price_asc': q=q.order_by(Product.price.asc())
    elif sort=='price_desc': q=q.order_by(Product.price.desc())
    else: q=q.order_by(Product.created_at.desc())
    products=q.paginate(page=page,per_page=12,error_out=False)
    return render_template('shop.html',products=products,categories=Category.query.all(),
                           current_cat=cat_slug,sort=sort,search=search)

@app.route('/product/<int:pid>')
def product_detail(pid):
    product=Product.query.get_or_404(pid)
    related=Product.query.filter_by(category_id=product.category_id,is_active=True).filter(Product.id!=pid).limit(4).all()
    reviews=Review.query.filter_by(product_id=pid,approved=True).order_by(Review.created_at.desc()).all()
    can_review=in_wishlist=False
    if current_user.is_authenticated:
        ordered=OrderItem.query.join(Order).filter(OrderItem.product_id==pid,Order.user_id==current_user.id,Order.payment_status=='Paid').first()
        already=Review.query.filter_by(product_id=pid,user_id=current_user.id).first()
        can_review=bool(ordered) and not already
        in_wishlist=bool(Wishlist.query.filter_by(user_id=current_user.id,product_id=pid).first())
    return render_template('product_detail.html',product=product,related=related,reviews=reviews,can_review=can_review,in_wishlist=in_wishlist)

@app.route('/product/<int:pid>/review',methods=['POST'])
@login_required
def add_review(pid):
    ordered=OrderItem.query.join(Order).filter(OrderItem.product_id==pid,Order.user_id==current_user.id,Order.payment_status=='Paid').first()
    if not ordered: flash('Only verified buyers can review.','danger'); return redirect(url_for('product_detail',pid=pid))
    if Review.query.filter_by(product_id=pid,user_id=current_user.id).first(): flash('Already reviewed.','warning'); return redirect(url_for('product_detail',pid=pid))
    db.session.add(Review(product_id=pid,user_id=current_user.id,order_id=ordered.order_id,
        rating=max(1,min(5,int(request.form.get('rating',5)))),
        title=request.form.get('title',''),body=request.form.get('body',''),verified_purchase=True))
    db.session.commit()
    flash('Review submitted! Appears after approval.','success')
    return redirect(url_for('product_detail',pid=pid))

@app.route('/wishlist/toggle/<int:pid>',methods=['POST'])
@login_required
def toggle_wishlist(pid):
    w=Wishlist.query.filter_by(user_id=current_user.id,product_id=pid).first()
    if w: db.session.delete(w); db.session.commit(); return jsonify({'status':'removed'})
    db.session.add(Wishlist(user_id=current_user.id,product_id=pid)); db.session.commit()
    return jsonify({'status':'added'})

@app.route('/wishlist')
@login_required
def wishlist():
    items=Wishlist.query.filter_by(user_id=current_user.id).order_by(Wishlist.created_at.desc()).all()
    return render_template('wishlist.html',items=items)

@app.route('/services')
def services():
    return render_template('services.html',services=Service.query.filter_by(is_active=True).all())

@app.route('/services/<slug>')
def service_detail(slug):
    return render_template('service_detail.html',service=Service.query.filter_by(slug=slug).first_or_404())

@app.route('/services/<slug>/book',methods=['GET','POST'])
@login_required
def book_service(slug):
    svc=Service.query.filter_by(slug=slug).first_or_404()
    if request.method=='POST':
        bn='BK-'+uuid.uuid4().hex[:8].upper()
        advance=round((svc.price_from or 0)*0.3,2)
        booking=Booking(booking_number=bn,service_id=svc.id,
            user_id=current_user.id if current_user.is_authenticated else None,
            customer_name=request.form.get('name'),customer_email=request.form.get('email'),
            customer_phone=request.form.get('phone'),event_date=request.form.get('event_date'),
            event_location=request.form.get('event_location'),requirements=request.form.get('requirements'),
            advance_paid=advance,total_price=svc.price_from)
        db.session.add(booking); db.session.commit()
        send_booking_confirmation(booking)
        qr_b64,upi_url=(None,None)
        if advance>0: qr_b64,upi_url=make_upi_qr(advance,bn)
        return render_template('booking_payment.html',booking=booking,service=svc,
                               qr_b64=qr_b64,upi_url=upi_url,advance=advance,
                               owner_upi=OWNER_UPI_ID,owner_name=OWNER_UPI_NAME,owner_phone=OWNER_PHONE)
    return render_template('book_service.html',service=svc)

@app.route('/booking/<bn>/confirm-payment',methods=['POST'])
def confirm_booking_payment(bn):
    booking=Booking.query.filter_by(booking_number=bn).first_or_404()
    txn=request.form.get('upi_txn_id','').strip()
    if txn: booking.upi_txn_id=txn; booking.payment_status='Advance Submitted'; booking.status='Confirmed'; db.session.commit()
    flash('Advance submitted! We will verify and confirm.','success')
    return redirect(url_for('booking_success',bn=bn))

@app.route('/booking/success/<bn>')
def booking_success(bn):
    return render_template('booking_success.html',booking=Booking.query.filter_by(booking_number=bn).first_or_404())

@app.route('/cart')
def cart():
    items,total=cart_full()
    coupon_code=request.cookies.get('coupon','')
    discount,coupon=0,None
    if coupon_code:
        coupon=Coupon.query.filter_by(code=coupon_code).first()
        if coupon_is_valid(coupon): discount=round(total*coupon.discount_pct/100,2)
        else: coupon=None
    shipping=0 if (total-discount)>=999 else 99
    grand_total=round(total-discount+shipping,2)
    return render_template('cart.html',items=items,total=total,discount=discount,
                           coupon=coupon,shipping=shipping,grand_total=grand_total)

@app.route('/coupon/apply',methods=['POST'])
def apply_coupon():
    code=request.form.get('coupon_code','').strip().upper()
    coupon=Coupon.query.filter_by(code=code).first()
    if not coupon_is_valid(coupon):
        flash('Invalid or expired coupon.','danger')
    else:
        resp=make_response(redirect(url_for('cart')))
        resp.set_cookie('coupon',code,max_age=3600)
        flash(f'Coupon applied! {coupon.discount_pct}% off.','success')
        return resp
    return redirect(url_for('cart'))

@app.route('/cart/add/<int:pid>',methods=['POST'])
def add_to_cart(pid):
    qty=int(request.form.get('qty',1)); cart=get_cart(); cart[str(pid)]=cart.get(str(pid),0)+qty
    resp=redirect(request.referrer or url_for('shop'))
    resp.set_cookie('cart',json.dumps(cart),max_age=604800)
    flash('Added to cart! 🎨','success'); return resp

@app.route('/cart/remove/<int:pid>',methods=['POST'])
def remove_from_cart(pid):
    cart=get_cart(); cart.pop(str(pid),None)
    resp=redirect(url_for('cart')); resp.set_cookie('cart',json.dumps(cart),max_age=604800); return resp

@app.route('/cart/update',methods=['POST'])
def update_cart():
    cart=get_cart()
    for k,v in request.form.items():
        if k.startswith('qty_'):
            pid=k.replace('qty_','')
            try:
                q=int(v)
                if q>0: cart[pid]=q
                else: cart.pop(pid,None)
            except: pass
    resp=redirect(url_for('cart')); resp.set_cookie('cart',json.dumps(cart),max_age=604800); return resp

@app.route('/checkout',methods=['GET','POST'])
@login_required
def checkout():
    items,subtotal=cart_full()
    if not items: flash('Cart is empty.','warning'); return redirect(url_for('shop'))
    coupon_code=request.cookies.get('coupon',''); discount,coupon=0,None
    if coupon_code:
        coupon=Coupon.query.filter_by(code=coupon_code).first()
        if coupon_is_valid(coupon): discount=round(subtotal*coupon.discount_pct/100,2)
        else: coupon=None; coupon_code=''
    shipping=0 if (subtotal-discount)>=999 else 99
    grand_total=round(subtotal-discount+shipping,2)
    if request.method=='POST':
        on='ART-'+uuid.uuid4().hex[:8].upper()
        order=Order(order_number=on,user_id=current_user.id if current_user.is_authenticated else None,
            total=grand_total,discount=discount,coupon_code=coupon_code or None,
            shipping_name=request.form.get('name'),shipping_email=request.form.get('email'),
            shipping_phone=request.form.get('phone'),shipping_address=request.form.get('address'),
            payment_method=request.form.get('payment','UPI'),notes=request.form.get('notes',''),
            status='Pending Payment',payment_status='Pending')
        db.session.add(order); db.session.flush()
        for item in items:
            db.session.add(OrderItem(order_id=order.id,product_id=item['product'].id,quantity=item['qty'],price=item['product'].price))
            if item['product'].stock>=item['qty']: item['product'].stock-=item['qty']
        if coupon: coupon.used_count+=1
        db.session.commit(); send_order_confirmation(order)
        resp=make_response(redirect(url_for('payment_page',order_number=on)))
        resp.set_cookie('cart','{}',max_age=0); resp.set_cookie('coupon','',max_age=0); return resp
    return render_template('checkout.html',items=items,subtotal=subtotal,discount=discount,shipping=shipping,grand_total=grand_total)

@app.route('/payment/<order_number>')
def payment_page(order_number):
    order=Order.query.filter_by(order_number=order_number).first_or_404()
    # ✅ FIXED: all amounts are order.total, no manual override possible
    amt=f"{order.total:.2f}"
    qr_b64,upi_url=make_upi_qr(order.total,order_number)
    gpay_url   =f"gpay://upi/pay?pa={OWNER_UPI_ID}&pn={OWNER_UPI_NAME.replace(' ','%20')}&am={amt}&cu=INR&tn=ArtNest%20{order_number}"
    phonepe_url=f"phonepe://pay?pa={OWNER_UPI_ID}&pn={OWNER_UPI_NAME.replace(' ','%20')}&am={amt}&cu=INR&tn=ArtNest%20{order_number}"
    paytm_url  =f"paytmmp://pay?pa={OWNER_UPI_ID}&pn={OWNER_UPI_NAME.replace(' ','%20')}&am={amt}&cu=INR&tn=ArtNest%20{order_number}"
    return render_template('payment.html',order=order,qr_b64=qr_b64,upi_url=upi_url,
        gpay_url=gpay_url,phonepe_url=phonepe_url,paytm_url=paytm_url,
        owner_upi=OWNER_UPI_ID,owner_name=OWNER_UPI_NAME,owner_phone=OWNER_PHONE)

@app.route('/payment/<order_number>/submit',methods=['POST'])
def submit_payment(order_number):
    order=Order.query.filter_by(order_number=order_number).first_or_404()
    txn=request.form.get('upi_txn_id','').strip()
    if not txn: flash('Please enter your UPI Transaction ID.','danger'); return redirect(url_for('payment_page',order_number=order_number))
    order.upi_txn_id=txn; order.payment_status='Submitted'; order.status='Payment Verification Pending'
    db.session.commit(); flash('Payment submitted! We will verify within 1–2 hours.','success')
    return redirect(url_for('order_success',order_number=order_number))

@app.route('/order/success/<order_number>')
def order_success(order_number):
    return render_template('order_success.html',order=Order.query.filter_by(order_number=order_number).first_or_404())

@app.route('/track',methods=['GET','POST'])
def track_order():
    order=None
    if request.method=='POST':
        order=Order.query.filter_by(order_number=request.form.get('order_number','')).first()
        if not order: flash('Order not found.','danger')
    return render_template('track_order.html',order=order)

@app.route('/about')
def about(): return render_template('about.html')

@app.route('/contact',methods=['GET','POST'])
def contact():
    if request.method=='POST':
        db.session.add(ContactMessage(
            name=request.form.get('name',''),email=request.form.get('email',''),
            phone=request.form.get('phone',''),subject=request.form.get('subject',''),
            message=request.form.get('message','')))
        db.session.commit()
        flash('Message sent! We\'ll reply within 24 hours. 🙏','success')
        return redirect(url_for('contact'))
    return render_template('contact.html')

@app.route('/login',methods=['GET','POST'])
def login():
    if current_user.is_authenticated: return redirect(url_for('index'))
    if request.method=='POST':
        user=User.query.filter_by(email=request.form.get('email','')).first()
        if user and check_password_hash(user.password,request.form.get('password','')):
            login_user(user,remember=True); return redirect(request.args.get('next') or url_for('index'))
        flash('Invalid email or password.','danger')
    return render_template('login.html')

@app.route('/register',methods=['GET','POST'])
def register():
    if current_user.is_authenticated: return redirect(url_for('index'))
    if request.method=='POST':
        if User.query.filter_by(email=request.form.get('email','')).first(): flash('Email already registered.','danger'); return redirect(url_for('register'))
        user=User(name=request.form.get('name',''),email=request.form.get('email',''),password=generate_password_hash(request.form.get('password','')))
        db.session.add(user); db.session.commit(); login_user(user)
        flash('Welcome to ArtNest! 🎨','success'); return redirect(url_for('index'))
    return render_template('register.html')

@app.route('/logout')
@login_required
def logout(): logout_user(); return redirect(url_for('index'))

@app.route('/profile',methods=['GET','POST'])
@login_required
def profile():
    if request.method=='POST':
        current_user.name=request.form.get('name',current_user.name)
        current_user.phone=request.form.get('phone','')
        current_user.address=request.form.get('address','')
        if request.form.get('new_password'): current_user.password=generate_password_hash(request.form.get('new_password'))
        db.session.commit(); flash('Profile updated!','success')
    orders=Order.query.filter_by(user_id=current_user.id).order_by(Order.created_at.desc()).all()
    bookings=Booking.query.filter_by(user_id=current_user.id).order_by(Booking.created_at.desc()).all()
    wl=Wishlist.query.filter_by(user_id=current_user.id).all()
    return render_template('profile.html',orders=orders,bookings=bookings,wishlist=wl)

# ══════════════════════════════════════════════════════
#  ADMIN
# ══════════════════════════════════════════════════════

def admin_required(f):
    @wraps(f)
    def dec(*a,**k):
        if not current_user.is_authenticated or not current_user.is_admin: abort(403)
        return f(*a,**k)
    return dec

@app.route('/admin')
@login_required
@admin_required
def admin_dashboard():
    return render_template('admin/dashboard.html',
        total_orders=Order.query.count(),
        pending_orders=Order.query.filter_by(payment_status='Submitted').count(),
        total_products=Product.query.count(), total_users=User.query.count(),
        revenue=db.session.query(db.func.sum(Order.total)).filter_by(payment_status='Paid').scalar() or 0,
        pending_reviews=Review.query.filter_by(approved=False).count(),
        new_bookings=Booking.query.filter_by(status='Enquiry').count(),
        new_messages=ContactMessage.query.filter_by(replied=False).count(),
        recent_orders=Order.query.order_by(Order.created_at.desc()).limit(8).all())

# Banners
@app.route('/admin/banners',methods=['GET','POST'])
@login_required
@admin_required
def admin_banners():
    if request.method=='POST':
        img=save_image(request.files.get('image'),folder='banners')
        db.session.add(Banner(title=request.form.get('title',''),subtitle=request.form.get('subtitle',''),
            btn_text=request.form.get('btn_text','Shop Now'),btn_link=request.form.get('btn_link','/shop'),
            bg_color=request.form.get('bg_color','#2d1f0e'),text_color=request.form.get('text_color','#ffffff'),
            image=img,sort_order=int(request.form.get('sort_order',0)),is_active=('is_active' in request.form)))
        db.session.commit(); flash('Banner added!','success')
    return render_template('admin/banners.html',banners=Banner.query.order_by(Banner.sort_order).all())

@app.route('/admin/banners/edit/<int:bid>',methods=['GET','POST'])
@login_required
@admin_required
def admin_edit_banner(bid):
    b=Banner.query.get_or_404(bid)
    if request.method=='POST':
        img=save_image(request.files.get('image'),folder='banners')
        if img: b.image=img
        b.title=request.form.get('title',b.title); b.subtitle=request.form.get('subtitle',b.subtitle)
        b.btn_text=request.form.get('btn_text',b.btn_text); b.btn_link=request.form.get('btn_link',b.btn_link)
        b.bg_color=request.form.get('bg_color',b.bg_color); b.text_color=request.form.get('text_color',b.text_color)
        b.sort_order=int(request.form.get('sort_order',b.sort_order)); b.is_active=('is_active' in request.form)
        db.session.commit(); flash('Banner updated!','success'); return redirect(url_for('admin_banners'))
    return render_template('admin/banner_form.html',banner=b)

@app.route('/admin/banners/delete/<int:bid>',methods=['POST'])
@login_required
@admin_required
def admin_delete_banner(bid):
    db.session.delete(Banner.query.get_or_404(bid)); db.session.commit(); flash('Banner deleted.','success')
    return redirect(url_for('admin_banners'))

# Products
@app.route('/admin/products')
@login_required
@admin_required
def admin_products():
    return render_template('admin/products.html',products=Product.query.order_by(Product.created_at.desc()).all())

@app.route('/admin/products/add',methods=['GET','POST'])
@login_required
@admin_required
def admin_add_product():
    cats=Category.query.all()
    if request.method=='POST':
        img=save_image(request.files.get('image')) or 'default.jpg'
        db.session.add(Product(name=request.form.get('name'),description=request.form.get('description'),
            price=float(request.form.get('price',0)),stock=int(request.form.get('stock',0)),
            category_id=int(request.form['category_id']) if request.form.get('category_id') else None,
            featured=('featured' in request.form),image=img))
        db.session.commit(); flash('Product added!','success'); return redirect(url_for('admin_products'))
    return render_template('admin/product_form.html',categories=cats,product=None)

@app.route('/admin/products/edit/<int:pid>',methods=['GET','POST'])
@login_required
@admin_required
def admin_edit_product(pid):
    p=Product.query.get_or_404(pid); cats=Category.query.all()
    if request.method=='POST':
        img=save_image(request.files.get('image'))
        if img: p.image=img
        p.name=request.form.get('name'); p.description=request.form.get('description')
        p.price=float(request.form.get('price',0)); p.stock=int(request.form.get('stock',0))
        p.category_id=int(request.form['category_id']) if request.form.get('category_id') else None
        p.featured=('featured' in request.form); p.is_active=('is_active' in request.form)
        db.session.commit(); flash('Product updated!','success'); return redirect(url_for('admin_products'))
    return render_template('admin/product_form.html',categories=cats,product=p)

@app.route('/admin/products/delete/<int:pid>',methods=['POST'])
@login_required
@admin_required
def admin_delete_product(pid):
    db.session.delete(Product.query.get_or_404(pid)); db.session.commit(); flash('Product deleted.','success')
    return redirect(url_for('admin_products'))

@app.route('/admin/categories',methods=['GET','POST'])
@login_required
@admin_required
def admin_categories():
    if request.method=='POST':
        name=request.form.get('name','')
        db.session.add(Category(name=name,slug=name.lower().replace(' ','-'),description=request.form.get('description','')))
        db.session.commit(); flash('Category added!','success')
    return render_template('admin/categories.html',categories=Category.query.all())

@app.route('/admin/categories/delete/<int:cid>',methods=['POST'])
@login_required
@admin_required
def admin_delete_category(cid):
    db.session.delete(Category.query.get_or_404(cid)); db.session.commit(); flash('Category deleted.','success')
    return redirect(url_for('admin_categories'))

@app.route('/admin/orders')
@login_required
@admin_required
def admin_orders():
    status=request.args.get('status','')
    q=Order.query
    if status: q=q.filter_by(payment_status=status)
    return render_template('admin/orders.html',orders=q.order_by(Order.created_at.desc()).all(),current_status=status)

@app.route('/admin/orders/<int:oid>')
@login_required
@admin_required
def admin_order_detail(oid): return render_template('admin/order_detail.html',order=Order.query.get_or_404(oid))

@app.route('/admin/orders/<int:oid>/verify',methods=['POST'])
@login_required
@admin_required
def admin_verify_payment(oid):
    o=Order.query.get_or_404(oid); o.payment_status='Paid'; o.status='Processing'; db.session.commit()
    send_payment_verified(o); flash('Payment verified! Customer notified.','success')
    return redirect(url_for('admin_order_detail',oid=oid))

@app.route('/admin/orders/<int:oid>/status',methods=['POST'])
@login_required
@admin_required
def admin_update_status(oid):
    o=Order.query.get_or_404(oid); o.status=request.form.get('status',o.status); db.session.commit()
    flash('Status updated.','success'); return redirect(url_for('admin_order_detail',oid=oid))

@app.route('/admin/reviews')
@login_required
@admin_required
def admin_reviews(): return render_template('admin/reviews.html',reviews=Review.query.order_by(Review.created_at.desc()).all())

@app.route('/admin/reviews/<int:rid>/approve',methods=['POST'])
@login_required
@admin_required
def admin_approve_review(rid):
    r=Review.query.get_or_404(rid); r.approved=not r.approved; db.session.commit()
    flash('Review updated.','success'); return redirect(url_for('admin_reviews'))

@app.route('/admin/reviews/<int:rid>/delete',methods=['POST'])
@login_required
@admin_required
def admin_delete_review(rid):
    db.session.delete(Review.query.get_or_404(rid)); db.session.commit()
    flash('Review deleted.','success'); return redirect(url_for('admin_reviews'))

@app.route('/admin/services',methods=['GET','POST'])
@login_required
@admin_required
def admin_services():
    if request.method=='POST':
        name=request.form.get('name',''); slug=name.lower().replace(' ','-').replace('&','-').replace('--','-')
        img=save_image(request.files.get('image')) or 'default.jpg'
        db.session.add(Service(name=name,slug=slug,description=request.form.get('description',''),
            price_from=float(request.form.get('price_from') or 0),price_to=float(request.form.get('price_to') or 0),
            icon=request.form.get('icon','✨'),image=img))
        db.session.commit(); flash('Service added!','success')
    return render_template('admin/services.html',services=Service.query.all())

@app.route('/admin/services/delete/<int:sid>',methods=['POST'])
@login_required
@admin_required
def admin_delete_service(sid):
    db.session.delete(Service.query.get_or_404(sid)); db.session.commit()
    flash('Service deleted.','success'); return redirect(url_for('admin_services'))

@app.route('/admin/bookings')
@login_required
@admin_required
def admin_bookings():
    status=request.args.get('status',''); q=Booking.query
    if status: q=q.filter_by(status=status)
    return render_template('admin/bookings.html',bookings=q.order_by(Booking.created_at.desc()).all(),current_status=status)

@app.route('/admin/bookings/<int:bid>')
@login_required
@admin_required
def admin_booking_detail(bid): return render_template('admin/booking_detail.html',booking=Booking.query.get_or_404(bid))

@app.route('/admin/bookings/<int:bid>/status',methods=['POST'])
@login_required
@admin_required
def admin_booking_status(bid):
    b=Booking.query.get_or_404(bid); b.status=request.form.get('status',b.status)
    b.total_price=float(request.form.get('total_price') or b.total_price or 0)
    b.admin_notes=request.form.get('admin_notes',b.admin_notes)
    if request.form.get('payment_status'): b.payment_status=request.form.get('payment_status')
    db.session.commit(); flash('Booking updated.','success'); return redirect(url_for('admin_booking_detail',bid=bid))

@app.route('/admin/coupons',methods=['GET','POST'])
@login_required
@admin_required
def admin_coupons():
    if request.method=='POST':
        db.session.add(Coupon(code=request.form.get('code','').strip().upper(),
            discount_pct=int(request.form.get('discount_pct',10)),
            max_uses=int(request.form.get('max_uses',100)),expires_at=request.form.get('expires_at','')))
        db.session.commit(); flash('Coupon created!','success')
    return render_template('admin/coupons.html',coupons=Coupon.query.order_by(Coupon.id.desc()).all())

@app.route('/admin/coupons/delete/<int:cid>',methods=['POST'])
@login_required
@admin_required
def admin_delete_coupon(cid):
    db.session.delete(Coupon.query.get_or_404(cid)); db.session.commit()
    flash('Coupon deleted.','success'); return redirect(url_for('admin_coupons'))

@app.route('/admin/messages')
@login_required
@admin_required
def admin_messages():
    return render_template('admin/messages.html',messages=ContactMessage.query.order_by(ContactMessage.created_at.desc()).all())

@app.route('/admin/messages/<int:mid>/reply',methods=['POST'])
@login_required
@admin_required
def admin_reply_message(mid):
    m=ContactMessage.query.get_or_404(mid); m.replied=True; db.session.commit()
    flash('Marked as replied.','success'); return redirect(url_for('admin_messages'))

@app.route('/admin/settings',methods=['GET','POST'])
@login_required
@admin_required
def admin_settings():
    if request.method=='POST':
        for key in ['shop_name','shop_tagline','about_intro','about_story','about_vision',
                    'contact_address','contact_phone','contact_email','contact_hours',
                    'instagram_url','facebook_url','whatsapp_url','announcement_text']:
            set_setting(key,request.form.get(key,''))
        flash('Settings saved!','success')
    return render_template('admin/settings.html')

@app.route('/admin/users')
@login_required
@admin_required
def admin_users(): return render_template('admin/users.html',users=User.query.order_by(User.created_at.desc()).all())

@app.route('/admin/users/toggle/<int:uid>',methods=['POST'])
@login_required
@admin_required
def admin_toggle_admin(uid):
    u=User.query.get_or_404(uid)
    if u.id!=current_user.id: u.is_admin=not u.is_admin; db.session.commit()
    return redirect(url_for('admin_users'))

# ══════════════════════════════════════════════════════
#  INIT DB
# ══════════════════════════════════════════════════════
def init_db():
    with app.app_context():
        db.create_all()
        if not User.query.filter_by(email='soumajit.bca@gmail.com').first():
            db.session.add(User(name='Soumajit',email='soumajit.bca@gmail.com',
                password=generate_password_hash('Admin@1234'),is_admin=True))
        for c in ['Paintings','Sculptures','Jewelry','Textiles','Ceramics','Punjabi Fabrics','Mixed Media']:
            if not Category.query.filter_by(name=c).first():
                db.session.add(Category(name=c,slug=c.lower().replace(' ','-')))
        for s in [
            {'name':'Punjabi Fabrics','slug':'punjabi-fabrics','icon':'👗','desc':'Premium handwoven Punjabi fabrics – Phulkari, Banarasi silk & more.','pf':500,'pt':5000},
            {'name':'Custom Tailoring','slug':'custom-tailoring','icon':'🧵','desc':'Expert tailoring for salwar kameez, lehengas & ethnic wear.','pf':800,'pt':8000},
            {'name':'Bridal & Festive Mehendi','slug':'bridal-mehendi','icon':'🌿','desc':'Stunning bridal & festive mehndi. Arabic, Rajasthani & fusion styles.','pf':1500,'pt':15000},
        ]:
            if not Service.query.filter_by(slug=s['slug']).first():
                db.session.add(Service(name=s['name'],slug=s['slug'],icon=s['icon'],description=s['desc'],price_from=s['pf'],price_to=s['pt']))
        if Banner.query.count()==0:
            db.session.add_all([
                Banner(title="Handmade Art for Your Home",subtitle="Discover unique paintings, sculptures & more",btn_text="Shop Art",btn_link="/shop",bg_color="#2d1f0e",sort_order=0),
                Banner(title="Authentic Punjabi Fabrics",subtitle="Phulkari, Banarasi silk & premium ethnic fabrics",btn_text="Explore Fabrics",btn_link="/services/punjabi-fabrics",bg_color="#4a1942",sort_order=1),
                Banner(title="Bridal Mehendi Bookings Open 🌿",subtitle="Book your slot for weddings & festive occasions",btn_text="Book Now",btn_link="/services/bridal-mehendi",bg_color="#1a3a2a",sort_order=2),
                Banner(title="Custom Tailoring Service 🧵",subtitle="Perfect fit ethnic wear crafted just for you",btn_text="Get Tailored",btn_link="/services/custom-tailoring",bg_color="#1a2a4a",sort_order=3),
            ])
        defaults={'shop_name':'ArtNest','shop_tagline':'Handmade with Love in India',
            'about_intro':'We are a passionate family-run business celebrating handmade art and Indian craftsmanship.',
            'about_story':'ArtNest was born from a love of handmade things. Every piece is crafted with skill, care, and cultural pride.',
            'about_vision':'To bring authentic Indian handmade art to every home.',
            'contact_address':'India','contact_phone':OWNER_PHONE,
            'contact_email':os.getenv('MAIL_USERNAME','artnest@gmail.com'),
            'contact_hours':'Mon–Sat, 10 AM – 7 PM',
            'announcement_text':'✨ Free shipping over ₹999 | 100% Handmade 🇮🇳 | Bridal Mehendi Bookings Open 🌿'}
        for k,v in defaults.items():
            if not SiteSetting.query.filter_by(key=k).first():
                db.session.add(SiteSetting(key=k,value=v))
        db.session.commit()
        print("✅ DB ready | Admin: soumajit.bca@gmail.com / Admin@1234")

if __name__=='__main__':
    init_db()
    app.run(debug=True,host='0.0.0.0',port=5000)
else:
    # ✅ Vercel / any WSGI server imports `app` directly and never runs the
    # __main__ block above, so tables + seed data must be created here too.
    init_db()
