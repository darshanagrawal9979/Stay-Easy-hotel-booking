import hashlib
import hmac
import os
import secrets
from datetime import date
from decimal import Decimal, InvalidOperation
from functools import wraps
from urllib.parse import urlsplit

import mysql.connector
from flask import Flask, abort, flash, g, redirect, render_template, request, session, url_for
from mysql.connector import IntegrityError
from werkzeug.security import check_password_hash, generate_password_hash


def parse_price(value):
    try:
        price = Decimal(value)
        if not price.is_finite() or not Decimal("1") <= price <= Decimal("99999999.99"):
            return None
        price = price.quantize(Decimal("0.01"))
        return price if price >= 1 else None
    except (InvalidOperation, TypeError, ValueError):
        return None


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.update(
        SECRET_KEY=os.getenv("SECRET_KEY") or secrets.token_hex(32),
        MYSQL_HOST=os.getenv("MYSQL_HOST", "127.0.0.1"),
        MYSQL_PORT=int(os.getenv("MYSQL_PORT", "3306")),
        MYSQL_USER=os.getenv("MYSQL_USER", "root"),
        MYSQL_PASSWORD=os.getenv("MYSQL_PASSWORD", ""),
        MYSQL_DATABASE=os.getenv("MYSQL_DATABASE", "stayease"),
        RAZORPAY_KEY_ID=os.getenv("RAZORPAY_KEY_ID", ""),
        RAZORPAY_KEY_SECRET=os.getenv("RAZORPAY_KEY_SECRET", ""),
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=os.getenv("SESSION_COOKIE_SECURE", "").lower() == "true",
    )
    if test_config:
        app.config.update(test_config)

    def db():
        if "db" not in g:
            g.db = mysql.connector.connect(
                host=app.config["MYSQL_HOST"],
                port=app.config["MYSQL_PORT"],
                user=app.config["MYSQL_USER"],
                **{"password": app.config["MYSQL_PASSWORD"]},
                database=app.config["MYSQL_DATABASE"],
                autocommit=True,
            )
        return g.db

    @app.teardown_appcontext
    def close_db(_error=None):
        connection = g.pop("db", None)
        if connection is not None and connection.is_connected():
            connection.close()

    def query(sql, values=(), one=False):
        cursor = db().cursor(dictionary=True)
        cursor.execute(sql, values)
        result = cursor.fetchone() if one else cursor.fetchall()
        cursor.close()
        return result

    def execute(sql, values=()):
        cursor = db().cursor()
        cursor.execute(sql, values)
        db().commit()
        result = cursor.lastrowid
        cursor.close()
        return result

    def csrf_token():
        if "csrf_token" not in session:
            session["csrf_token"] = secrets.token_hex(32)
        return session["csrf_token"]

    app.jinja_env.globals["csrf_token"] = csrf_token

    @app.before_request
    def protect_forms():
        if request.method == "POST":
            expected = session.get("csrf_token", "")
            supplied = request.form.get("csrf_token", "")
            if not expected or not hmac.compare_digest(expected, supplied):
                abort(400, "The form expired. Please try again.")

    @app.context_processor
    def inject_user():
        return {"current_user": session.get("user")}

    def login_required(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if not session.get("user"):
                flash("Please sign in to continue.", "warning")
                return redirect(url_for("login", next=request.path))
            return view(*args, **kwargs)
        return wrapped

    def admin_required(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if not session.get("user"):
                flash("Please sign in to continue.", "warning")
                return redirect(url_for("login"))
            if session["user"].get("role") != "admin":
                abort(403)
            return view(*args, **kwargs)
        return wrapped

    def get_room(room_id):
        room = query(
            """SELECT r.*, c.name AS category_name FROM rooms r
               JOIN categories c ON c.id = r.category_id
               WHERE r.id = %s AND r.is_active = 1""",
            (room_id,), one=True,
        )
        if room is None:
            abort(404)
        return room

    def room_is_available(room_id, check_in, check_out):
        conflict = query(
            """SELECT id FROM bookings
               WHERE room_id = %s AND (
                     status = 'confirmed' OR
                     (status = 'pending' AND created_at >= DATE_SUB(CURRENT_TIMESTAMP(), INTERVAL 30 MINUTE))
               )
                 AND check_in < %s AND check_out > %s LIMIT 1""",
            (room_id, check_out, check_in), one=True,
        )
        return conflict is None

    @app.route("/")
    def index():
        rooms = query(
            """SELECT r.*, c.name AS category_name FROM rooms r
               JOIN categories c ON c.id = r.category_id
               WHERE r.is_active = 1 ORDER BY r.featured DESC, r.id DESC LIMIT 6"""
        )
        categories = query("SELECT id, name FROM categories ORDER BY name")
        return render_template("index.html", rooms=rooms, categories=categories)

    @app.route("/rooms")
    def rooms():
        check_in = request.args.get("check_in", "")
        check_out = request.args.get("check_out", "")
        category_id = request.args.get("category", "")
        clauses = ["r.is_active = 1"]
        values = []
        if category_id.isdigit():
            clauses.append("r.category_id = %s")
            values.append(int(category_id))
        if check_in or check_out:
            if not check_in or not check_out:
                flash("Choose both check-in and check-out dates.", "warning")
                return redirect(url_for("rooms"))
            try:
                start, end = date.fromisoformat(check_in), date.fromisoformat(check_out)
            except ValueError:
                flash("Choose valid check-in and check-out dates.", "warning")
                return redirect(url_for("rooms"))
            if start >= end or start < date.today():
                flash("Check-out must be after check-in and dates cannot be in the past.", "warning")
                return redirect(url_for("rooms"))
            clauses.append(
                """NOT EXISTS (SELECT 1 FROM bookings b WHERE b.room_id = r.id
                   AND (b.status = 'confirmed' OR (
                       b.status = 'pending'
                       AND b.created_at >= DATE_SUB(CURRENT_TIMESTAMP(), INTERVAL 30 MINUTE)
                   ))
                   AND b.check_in < %s AND b.check_out > %s)"""
            )
            values.extend((end, start))
        statement = (
            "SELECT r.*, c.name AS category_name FROM rooms r "
            "JOIN categories c ON c.id = r.category_id WHERE "
            + " AND ".join(clauses)
            + " ORDER BY r.featured DESC, r.price_per_night"
        )
        results = query(statement, tuple(values))
        categories = query("SELECT id, name FROM categories ORDER BY name")
        return render_template(
            "rooms.html", rooms=results, categories=categories,
            check_in=check_in, check_out=check_out, selected_category=category_id,
        )

    @app.route("/rooms/<int:room_id>", methods=["GET", "POST"])
    def room_detail(room_id):
        room = get_room(room_id)
        if request.method == "POST":
            if not session.get("user"):
                flash("Sign in to share a review.", "warning")
                return redirect(url_for("login"))
            rating = request.form.get("rating", type=int)
            text = request.form.get("review", "").strip()
            if rating not in range(1, 6) or not text or len(text) > 1500:
                flash("Enter a review and choose a rating from 1 to 5.", "danger")
            else:
                execute(
                    "INSERT INTO reviews (user_id, room_id, rating, comment) VALUES (%s, %s, %s, %s)",
                    (session["user"]["id"], room_id, rating, text),
                )
                flash("Thank you for sharing your stay.", "success")
            return redirect(url_for("room_detail", room_id=room_id))
        reviews = query(
            """SELECT rv.rating, rv.comment, rv.created_at, u.name AS guest_name
               FROM reviews rv JOIN users u ON u.id = rv.user_id
               WHERE rv.room_id = %s ORDER BY rv.created_at DESC""",
            (room_id,),
        )
        return render_template("room_detail.html", room=room, reviews=reviews)

    @app.route("/register", methods=["GET", "POST"])
    def register():
        if request.method == "POST":
            name = request.form.get("name", "").strip()
            email = request.form.get("email", "").strip().lower()
            password = request.form.get("password", "")
            if not name or len(name) > 100 or len(email) > 255 or "@" not in email or len(password) < 8:
                flash("Enter a valid name and email, and a password of at least 8 characters.", "danger")
                return render_template("register.html")
            try:
                execute(
                    "INSERT INTO users (name, email, password_hash) VALUES (%s, %s, %s)",
                    (name, email, generate_password_hash(password)),
                )
            except IntegrityError:
                flash("An account with that email already exists.", "warning")
                return render_template("register.html")
            flash("Your account is ready. Please sign in.", "success")
            return redirect(url_for("login"))
        return render_template("register.html")

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if request.method == "POST":
            user = query("SELECT * FROM users WHERE email = %s", (request.form.get("email", "").strip().lower(),), one=True)
            if user and check_password_hash(user["password_hash"], request.form.get("password", "")):
                session.clear()
                session["user"] = {"id": user["id"], "name": user["name"], "email": user["email"], "role": user["role"]}
                next_url = request.args.get("next")
                if (
                    next_url and next_url.startswith("/") and not next_url.startswith("//")
                    and "\\" not in next_url and not urlsplit(next_url).netloc
                ):
                    return redirect(next_url)
                return redirect(url_for("index"))
            flash("Email or password was incorrect.", "danger")
        return render_template("login.html")

    @app.route("/logout", methods=["POST"])
    @login_required
    def logout():
        session.clear()
        flash("You have been signed out.", "success")
        return redirect(url_for("index"))

    @app.route("/profile", methods=["GET", "POST"])
    @login_required
    def profile():
        user_id = session["user"]["id"]
        if request.method == "POST":
            name = request.form.get("name", "").strip()
            email = request.form.get("email", "").strip().lower()
            old_password = request.form.get("current_password", "")
            new_password = request.form.get("new_password", "")
            user = query("SELECT * FROM users WHERE id = %s", (user_id,), one=True)
            if not name or len(name) > 100 or not email or len(email) > 255:
                flash("Name and email are required.", "danger")
            elif new_password and (
                len(new_password) < 8 or not check_password_hash(user["password_hash"], old_password)
            ):
                flash("A valid current password and new password of at least 8 characters are required.", "danger")
            else:
                try:
                    if new_password:
                        execute(
                            "UPDATE users SET name = %s, email = %s, password_hash = %s WHERE id = %s",
                            (name, email, generate_password_hash(new_password), user_id),
                        )
                    else:
                        execute("UPDATE users SET name = %s, email = %s WHERE id = %s", (name, email, user_id))
                    session["user"].update(name=name, email=email)
                    flash("Your profile has been updated.", "success")
                except IntegrityError:
                    flash("That email address is already in use.", "warning")
            return redirect(url_for("profile"))
        user = query("SELECT name, email, created_at FROM users WHERE id = %s", (user_id,), one=True)
        return render_template("profile.html", user=user)

    @app.route("/bookings", methods=["GET", "POST"])
    @login_required
    def bookings():
        if request.method == "POST":
            room_id = request.form.get("room_id", type=int)
            try:
                start = date.fromisoformat(request.form.get("check_in", ""))
                end = date.fromisoformat(request.form.get("check_out", ""))
            except ValueError:
                flash("Choose valid check-in and check-out dates.", "danger")
                return redirect(url_for("rooms"))
            if start < date.today() or end <= start:
                flash("Choose a future check-in and a later check-out.", "danger")
                return redirect(
                    url_for("room_detail", room_id=room_id) if room_id else url_for("rooms")
                )
            room = get_room(room_id)
            nights = (end - start).days
            total = Decimal(room["price_per_night"]) * nights
            if nights > 32767 or total > Decimal("99999999.99"):
                flash("That stay is longer or more expensive than can be booked online.", "warning")
                return redirect(url_for("room_detail", room_id=room_id))
            connection = db()
            cursor = connection.cursor()
            try:
                connection.start_transaction()
                cursor.execute("SELECT id FROM rooms WHERE id = %s AND is_active = 1 FOR UPDATE", (room_id,))
                if cursor.fetchone() is None:
                    connection.rollback()
                    abort(404)
                if not room_is_available(room_id, start, end):
                    connection.rollback()
                    flash("That room is no longer available for those dates.", "warning")
                    return redirect(url_for("room_detail", room_id=room_id))
                cursor.execute(
                    """INSERT INTO bookings (user_id, room_id, check_in, check_out, nights, total_price)
                       VALUES (%s, %s, %s, %s, %s, %s)""",
                    (session["user"]["id"], room_id, start, end, nights, total),
                )
                booking_id = cursor.lastrowid
                connection.commit()
            except Exception:
                connection.rollback()
                raise
            finally:
                cursor.close()
            razorpay_order_id = None
            if app.config["RAZORPAY_KEY_ID"] and app.config["RAZORPAY_KEY_SECRET"]:
                try:
                    import razorpay
                    client = razorpay.Client(
                        auth=(app.config["RAZORPAY_KEY_ID"], app.config["RAZORPAY_KEY_SECRET"])
                    )
                    order = client.order.create({
                        "amount": int(total * 100), "currency": "INR",
                        "receipt": f"stay-{booking_id}",
                    })
                    razorpay_order_id = order["id"]
                    execute(
                        """INSERT INTO payments (booking_id, amount, currency, status, razorpay_order_id)
                           VALUES (%s, %s, 'INR', 'created', %s)""",
                        (booking_id, total, razorpay_order_id),
                    )
                except Exception:
                    app.logger.exception("Could not create Razorpay order for booking %s", booking_id)
                    flash("Your booking was saved, but payment setup failed. Contact the hotel to complete payment.", "warning")
            return render_template(
                "checkout.html", booking_id=booking_id, room=room, start=start, end=end,
                nights=nights, total=total, order_id=razorpay_order_id,
            )
        reservations = query(
            """SELECT b.*, r.name AS room_name, r.image_url,
                      p.status AS payment_status FROM bookings b
               JOIN rooms r ON r.id = b.room_id
               LEFT JOIN payments p ON p.booking_id = b.id
               WHERE b.user_id = %s ORDER BY b.created_at DESC""",
            (session["user"]["id"],),
        )
        return render_template("bookings.html", bookings=reservations)

    @app.route("/bookings/<int:booking_id>/cancel", methods=["POST"])
    @login_required
    def cancel_booking(booking_id):
        booking = query(
            "SELECT id, status FROM bookings WHERE id = %s AND user_id = %s",
            (booking_id, session["user"]["id"]), one=True,
        )
        if not booking:
            abort(404)
        if booking["status"] not in ("pending", "confirmed"):
            flash("This booking can no longer be cancelled.", "warning")
        else:
            execute("UPDATE bookings SET status = 'cancelled' WHERE id = %s", (booking_id,))
            flash("Your booking has been cancelled.", "success")
        return redirect(url_for("bookings"))

    @app.route("/payments/verify", methods=["POST"])
    @login_required
    def verify_payment():
        booking_id = request.form.get("booking_id", type=int)
        payment_id = request.form.get("razorpay_payment_id", "")
        order_id = request.form.get("razorpay_order_id", "")
        signature = request.form.get("razorpay_signature", "")
        payment = query(
            """SELECT p.id, p.razorpay_order_id, b.status FROM payments p
               JOIN bookings b ON b.id = p.booking_id
               WHERE b.id = %s AND b.user_id = %s""",
            (booking_id, session["user"]["id"]), one=True,
        )
        if (
            not payment or payment["status"] != "pending" or not payment_id
            or order_id != payment["razorpay_order_id"]
        ):
            abort(400)
        secret = app.config["RAZORPAY_KEY_SECRET"]
        expected = hmac.new(secret.encode(), f"{order_id}|{payment_id}".encode(), hashlib.sha256).hexdigest()
        if not secret or not hmac.compare_digest(expected, signature):
            abort(400, "Payment could not be verified.")
        execute(
            "UPDATE payments SET status = 'paid', razorpay_payment_id = %s WHERE id = %s",
            (payment_id, payment["id"]),
        )
        execute("UPDATE bookings SET status = 'confirmed' WHERE id = %s", (booking_id,))
        flash("Payment received. Your stay is confirmed.", "success")
        return redirect(url_for("bookings"))

    @app.route("/admin")
    @admin_required
    def admin_dashboard():
        counts = {
            "users": query("SELECT COUNT(*) AS n FROM users", one=True)["n"],
            "rooms": query("SELECT COUNT(*) AS n FROM rooms WHERE is_active = 1", one=True)["n"],
            "bookings": query("SELECT COUNT(*) AS n FROM bookings", one=True)["n"],
            "revenue": query("SELECT COALESCE(SUM(amount), 0) AS n FROM payments WHERE status = 'paid'", one=True)["n"],
        }
        return render_template("admin/dashboard.html", counts=counts)

    @app.route("/admin/rooms", methods=["GET", "POST"])
    @admin_required
    def admin_rooms():
        categories = query("SELECT id, name FROM categories ORDER BY name")
        if request.method == "POST":
            name = request.form.get("name", "").strip()
            description = request.form.get("description", "").strip()
            category_id = request.form.get("category_id", type=int)
            price = parse_price(request.form.get("price_per_night", ""))
            capacity = request.form.get("capacity", type=int)
            image_url = request.form.get("image_url", "").strip()
            if (
                not name or len(name) > 120 or len(description) > 60000
                or not category_id or price is None or not capacity or not 1 <= capacity <= 50
                or len(image_url) > 1000
            ):
                flash("Provide a room name, category, positive price and valid capacity.", "danger")
            else:
                execute(
                    """INSERT INTO rooms (category_id, name, description, price_per_night, capacity, image_url, featured)
                       VALUES (%s, %s, %s, %s, %s, %s, %s)""",
                    (category_id, name, description, price, capacity, image_url, bool(request.form.get("featured"))),
                )
                flash("Room added.", "success")
            return redirect(url_for("admin_rooms"))
        rooms_list = query(
            """SELECT r.*, c.name AS category_name FROM rooms r
               JOIN categories c ON c.id = r.category_id ORDER BY r.is_active DESC, r.name"""
        )
        return render_template("admin/rooms.html", rooms=rooms_list, categories=categories)

    @app.route("/admin/rooms/<int:room_id>/edit", methods=["GET", "POST"])
    @admin_required
    def edit_room(room_id):
        room = query("SELECT * FROM rooms WHERE id = %s", (room_id,), one=True)
        if not room:
            abort(404)
        categories = query("SELECT id, name FROM categories ORDER BY name")
        if request.method == "POST":
            name = request.form.get("name", "").strip()
            description = request.form.get("description", "").strip()
            category_id = request.form.get("category_id", type=int)
            price = parse_price(request.form.get("price_per_night", ""))
            capacity = request.form.get("capacity", type=int)
            image_url = request.form.get("image_url", "").strip()
            if (
                not name or len(name) > 120 or len(description) > 60000
                or not category_id or price is None or not capacity or not 1 <= capacity <= 50
                or len(image_url) > 1000
            ):
                flash("Provide a room name, category, positive price and valid capacity.", "danger")
            else:
                execute(
                    """UPDATE rooms SET category_id = %s, name = %s, description = %s,
                       price_per_night = %s, capacity = %s, image_url = %s, featured = %s
                       WHERE id = %s""",
                    (category_id, name, description, price, capacity, image_url,
                     bool(request.form.get("featured")), room_id),
                )
                flash("Room updated.", "success")
                return redirect(url_for("admin_rooms"))
        return render_template("admin/room_edit.html", room=room, categories=categories)

    @app.route("/admin/rooms/<int:room_id>/archive", methods=["POST"])
    @admin_required
    def archive_room(room_id):
        execute("UPDATE rooms SET is_active = 0 WHERE id = %s", (room_id,))
        flash("Room removed from public listings.", "success")
        return redirect(url_for("admin_rooms"))

    @app.route("/admin/categories", methods=["GET", "POST"])
    @admin_required
    def admin_categories():
        if request.method == "POST":
            name = request.form.get("name", "").strip()
            if not name or len(name) > 80:
                flash("Enter a category name up to 80 characters.", "danger")
            else:
                try:
                    execute("INSERT INTO categories (name) VALUES (%s)", (name,))
                    flash("Category added.", "success")
                except IntegrityError:
                    flash("That category already exists.", "warning")
            return redirect(url_for("admin_categories"))
        categories = query(
            """SELECT c.id, c.name, COUNT(r.id) AS room_count FROM categories c
               LEFT JOIN rooms r ON r.category_id = c.id GROUP BY c.id ORDER BY c.name"""
        )
        return render_template("admin/categories.html", categories=categories)

    @app.route("/admin/categories/<int:category_id>/edit", methods=["POST"])
    @admin_required
    def edit_category(category_id):
        name = request.form.get("name", "").strip()
        if not name or len(name) > 80:
            flash("Enter a category name up to 80 characters.", "danger")
        else:
            try:
                execute("UPDATE categories SET name = %s WHERE id = %s", (name, category_id))
                flash("Category updated.", "success")
            except IntegrityError:
                db().rollback()
                flash("That category already exists.", "warning")
        return redirect(url_for("admin_categories"))

    @app.route("/admin/categories/<int:category_id>/delete", methods=["POST"])
    @admin_required
    def delete_category(category_id):
        try:
            cursor = db().cursor()
            cursor.execute("DELETE FROM categories WHERE id = %s", (category_id,))
            db().commit()
            cursor.close()
            flash("Category deleted.", "success")
        except IntegrityError:
            db().rollback()
            flash("Reassign or remove this category's rooms before deleting it.", "warning")
        return redirect(url_for("admin_categories"))

    @app.route("/admin/users", methods=["GET", "POST"])
    @admin_required
    def admin_users():
        if request.method == "POST":
            user_id = request.form.get("user_id", type=int)
            role = request.form.get("role")
            if user_id == session["user"]["id"] or role not in ("customer", "admin"):
                abort(400)
            execute("UPDATE users SET role = %s WHERE id = %s", (role, user_id))
            flash("User access updated.", "success")
            return redirect(url_for("admin_users"))
        users = query(
            """SELECT u.id, u.name, u.email, u.role, u.created_at,
                      COUNT(b.id) AS booking_count FROM users u
               LEFT JOIN bookings b ON b.user_id = u.id GROUP BY u.id ORDER BY u.created_at DESC"""
        )
        return render_template("admin/users.html", users=users)

    @app.route("/admin/bookings", methods=["GET", "POST"])
    @admin_required
    def admin_bookings():
        if request.method == "POST":
            booking_id = request.form.get("booking_id", type=int)
            status = request.form.get("status")
            if status not in ("pending", "confirmed", "cancelled", "completed"):
                abort(400)
            execute("UPDATE bookings SET status = %s WHERE id = %s", (status, booking_id))
            flash("Booking status updated.", "success")
            return redirect(url_for("admin_bookings"))
        reservations = query(
            """SELECT b.*, u.name AS guest_name, u.email, r.name AS room_name,
                      p.status AS payment_status FROM bookings b
               JOIN users u ON u.id = b.user_id JOIN rooms r ON r.id = b.room_id
               LEFT JOIN payments p ON p.booking_id = b.id ORDER BY b.created_at DESC"""
        )
        return render_template("admin/bookings.html", bookings=reservations)

    @app.route("/admin/payments", methods=["GET", "POST"])
    @admin_required
    def admin_payments():
        if request.method == "POST":
            payment_id = request.form.get("payment_id", type=int)
            status = request.form.get("status")
            if status not in ("created", "paid", "failed", "refunded"):
                abort(400)
            execute("UPDATE payments SET status = %s WHERE id = %s", (status, payment_id))
            flash("Payment status updated.", "success")
            return redirect(url_for("admin_payments"))
        payments = query(
            """SELECT p.*, b.user_id, u.name AS guest_name, r.name AS room_name
               FROM payments p JOIN bookings b ON b.id = p.booking_id
               JOIN users u ON u.id = b.user_id JOIN rooms r ON r.id = b.room_id
               ORDER BY p.created_at DESC"""
        )
        return render_template("admin/payments.html", payments=payments)

    @app.cli.command("create-admin")
    def create_admin():
        """Create or promote an account using ADMIN_NAME, ADMIN_EMAIL and ADMIN_PASSWORD."""
        name = os.getenv("ADMIN_NAME", "").strip()
        email = os.getenv("ADMIN_EMAIL", "").strip().lower()
        password = os.getenv("ADMIN_PASSWORD", "")
        if not name or "@" not in email or len(password) < 12:
            raise SystemExit("Set ADMIN_NAME, ADMIN_EMAIL and ADMIN_PASSWORD (at least 12 characters).")
        existing = query("SELECT id FROM users WHERE email = %s", (email,), one=True)
        if existing:
            execute(
                "UPDATE users SET name = %s, role = 'admin', password_hash = %s WHERE id = %s",
                (name, generate_password_hash(password), existing["id"]),
            )
        else:
            execute(
                "INSERT INTO users (name, email, password_hash, role) VALUES (%s, %s, %s, 'admin')",
                (name, email, generate_password_hash(password)),
            )
        print(f"Administrator account ready for {email}")

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=os.getenv("FLASK_DEBUG", "").lower() == "true")
