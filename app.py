import os
import re
import uuid
from pathlib import Path
from werkzeug.utils import secure_filename
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent

load_dotenv(BASE_DIR / ".env", override=True)

RAZORPAY_KEY_ID = os.getenv("RAZORPAY_KEY_ID")
RAZORPAY_KEY_SECRET = os.getenv("RAZORPAY_KEY_SECRET")
from dotenv import load_dotenv

load_dotenv()
import mysql.connector
from flask import jsonify
from decimal import Decimal, ROUND_HALF_UP
import razorpay
from datetime import date, datetime, timedelta
from functools import wraps

from dotenv import load_dotenv
from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    flash,
    session
)
from werkzeug.security import generate_password_hash, check_password_hash


# =========================================================
# APPLICATION CONFIGURATION
# =========================================================

load_dotenv()

app = Flask(__name__)

app.secret_key = os.getenv(
    "SECRET_KEY",
    "stayease-development-secret-key-change-this"
)

app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

EMAIL_REGEX = r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$"


# =========================================================
# DATABASE CONFIGURATION
# =========================================================

DB_CONFIG = {
    "host": os.getenv("DB_HOST", "127.0.0.1"),
    "port": int(os.getenv("DB_PORT", "3306")),
    "user": os.getenv("DB_USER", "root"),
    "password": os.getenv("DB_PASSWORD", ""),
    "database": os.getenv("DB_NAME", "stayease_db")
}


def get_db():
    """Create and return a MySQL database connection."""
    return mysql.connector.connect(**DB_CONFIG)


def close_db(conn, cursor):
    """Safely close cursor and connection."""
    if cursor:
        cursor.close()
    if conn and conn.is_connected():
        conn.close()


# =========================================================
# AUTHENTICATION DECORATORS
# =========================================================

def login_required(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in to continue.", "warning")
            return redirect(url_for("login"))

        return func(*args, **kwargs)

    return wrapper


def admin_required(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        if "admin_id" not in session:
            flash("Please log in as an administrator.", "warning")
            return redirect(url_for("admin_login"))

        return func(*args, **kwargs)

    return wrapper


# =========================================================
# HOME PAGE
# =========================================================


@app.route("/")
def index():
    conn = None
    cursor = None
    featured_rooms = []

    try:
        conn = get_db()
        cursor = conn.cursor(dictionary=True)

        cursor.execute("""
            SELECT
                r.*,
                c.name AS category_name
            FROM rooms r
            LEFT JOIN categories c
                ON r.category_id = c.id
            WHERE LOWER(TRIM(r.status)) = 'available'
            ORDER BY r.id DESC
            LIMIT 6
        """)

        featured_rooms = cursor.fetchall()

    except mysql.connector.Error:
        app.logger.exception("Home page database error")
        flash("Unable to load featured rooms.", "error")

    finally:
        close_db(conn, cursor)

    return render_template(
        "index.html",
        featured_rooms=featured_rooms,
        rooms=featured_rooms
    )


# =========================================================
# OUR ROOMS
# =========================================================
@app.route("/rooms")
def rooms():
    conn = None
    cursor = None

    all_rooms = []
    categories = []

    search = request.args.get("search", "").strip()
    selected_category = request.args.get("category", "All").strip()

    try:
        conn = get_db()
        cursor = conn.cursor(dictionary=True)

        # Fetch all room categories
        cursor.execute("""
            SELECT id, name
            FROM categories
            ORDER BY name ASC
        """)

        categories = cursor.fetchall()

        # Fetch available rooms
        query = """
            SELECT
                r.*,
                c.name AS category_name
            FROM rooms r
            LEFT JOIN categories c
                ON r.category_id = c.id
            WHERE LOWER(r.status) = 'available'
        """

        params = []

        # Search filter
        if search:
            query += """
                AND (
                    r.room_name LIKE %s
                    OR r.room_type LIKE %s
                    OR r.description LIKE %s
                )
            """

            search_value = f"%{search}%"

            params.extend([
                search_value,
                search_value,
                search_value
            ])

        # Category filter
        if selected_category != "All":
            try:
                category_id = int(selected_category)

                query += " AND r.category_id = %s"
                params.append(category_id)

            except ValueError:
                selected_category = "All"

        query += " ORDER BY r.id DESC"

        cursor.execute(query, tuple(params))
        all_rooms = cursor.fetchall()

    except mysql.connector.Error:
        app.logger.exception("Rooms page database error")
        flash("Unable to load rooms. Please try again.", "error")

    finally:
        close_db(conn, cursor)

    return render_template(
        "rooms.html",
        rooms=all_rooms,
        categories=categories,
        search=search,
        selected_category=selected_category
    )

# =========================================================
# ROOM DETAILS
# =========================================================

@app.route("/room/<int:room_id>")
def view_room(room_id):
    conn = None
    cursor = None

    try:
        conn = get_db()
        cursor = conn.cursor(dictionary=True)

        cursor.execute("""
            SELECT
                r.*,
                c.name AS category_name
            FROM rooms r
            LEFT JOIN categories c ON r.category_id = c.id
            WHERE r.id = %s
        """, (room_id,))

        room = cursor.fetchone()

        if not room:
            flash("Room not found.", "error")
            return redirect(url_for("rooms"))

        room["gallery_images"] = []

        if room.get("image"):
            room["gallery_images"].append(room["image"])

        # Additional gallery images are optional.
        try:
            cursor.execute("""
                SELECT image_path
                FROM room_images
                WHERE room_id = %s
                ORDER BY id ASC
            """, (room_id,))

            for image in cursor.fetchall():
                if image.get("image_path"):
                    room["gallery_images"].append(image["image_path"])

        except mysql.connector.Error:
            app.logger.warning("Could not load additional room images.")

        return render_template("room_detail.html", room=room)

    except mysql.connector.Error:
        app.logger.exception("Room detail database error")
        flash("Unable to load room details.", "error")
        return redirect(url_for("rooms"))

    finally:
        close_db(conn, cursor)

@app.route("/contact", methods=["GET", "POST"])
def contact():

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        subject = request.form.get("subject", "").strip()
        message = request.form.get("message", "").strip()

        # Validation
        if not all([name, email, subject, message]):
            flash("Please fill in all fields.", "error")
            return redirect(url_for("contact"))

        if len(name) > 100 or len(email) > 254:
            flash("Name or email is too long.", "error")
            return redirect(url_for("contact"))

        if len(subject) > 150 or len(message) > 5000:
            flash("Subject or message is too long.", "error")
            return redirect(url_for("contact"))

        conn = None
        cursor = None

        try:
            conn = get_db()
            cursor = conn.cursor()

            cursor.execute("""
                INSERT INTO contact_messages
                (name, email, subject, message)
                VALUES (%s, %s, %s, %s)
            """, (name, email, subject, message))

            conn.commit()

            flash(
                "Your message has been sent successfully!",
                "success"
            )

            return redirect(url_for("contact"))

        except Exception:
            if conn:
                conn.rollback()

            app.logger.exception("CONTACT FORM ERROR")

            flash(
                "Unable to send your message. Please try again.",
                "error"
            )

        finally:
            if cursor:
                cursor.close()

            if conn and conn.is_connected():
                conn.close()

    return render_template("contact.html")

# =========================================================
# STATIC PAGES
# =========================================================

@app.route("/facilities")
def facilities():
    return render_template("facilities.html")


@app.route("/about")
def about():
    return render_template("about.html")


# =========================================================
# USER REGISTRATION
# =========================================================

@app.route("/register", methods=["GET", "POST"])
def register():
    if "user_id" in session:
        return redirect(url_for("profile"))

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not name or not email or not password:
            flash("Please fill in all fields.", "error")
            return redirect(url_for("register"))

        if not re.match(EMAIL_REGEX, email):
            flash("Please enter a valid email address.", "error")
            return redirect(url_for("register"))

        if len(password) < 6:
            flash("Password must contain at least 6 characters.", "error")
            return redirect(url_for("register"))

        conn = None
        cursor = None

        try:
            conn = get_db()
            cursor = conn.cursor(dictionary=True)

            cursor.execute(
                "SELECT id FROM users WHERE email = %s", (email,)
            )

            if cursor.fetchone():
                flash("An account with this email already exists.", "error")
                return redirect(url_for("register"))

            password_hash = generate_password_hash(password)

            cursor.execute("""
                INSERT INTO users (name, email, password_hash)
                VALUES (%s, %s, %s)
            """, (name, email, password_hash))

            conn.commit()

            flash("Registration successful. Please log in.", "success")
            return redirect(url_for("login"))

        except mysql.connector.Error:
            if conn:
                conn.rollback()

            app.logger.exception("Registration database error")
            flash("Registration failed. Please try again.", "error")

        finally:
            close_db(conn, cursor)

    return render_template("register.html")


# =========================================================
# USER LOGIN
# Admins and customers use the same login form.
# Admin accounts are checked first.
# =========================================================

@app.route("/login", methods=["GET", "POST"])
def login():
    if "admin_id" in session:
        return redirect(url_for("admin_dashboard"))

    if "user_id" in session:
        return redirect(url_for("profile"))

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not email or not password:
            flash("Please enter your email and password.", "error")
            return redirect(url_for("login"))

        conn = None
        cursor = None

        try:
            conn = get_db()
            cursor = conn.cursor(dictionary=True)

            # First check the administrators table.
            admin = None
            try:
                cursor.execute("""
                    SELECT *
                    FROM admins
                    WHERE email = %s
                    LIMIT 1
                """, (email,))
                admin = cursor.fetchone()
            except mysql.connector.Error:
                app.logger.warning("Could not query admins table.")

            if admin and check_password_hash(
                admin["password_hash"], password
            ):
                session.clear()
                session["admin_id"] = admin["id"]
                session["admin_name"] = admin["name"]

                flash("Welcome to the admin dashboard.", "success")
                return redirect(url_for("admin_dashboard"))

            # If not an admin, check the customers table.
            cursor.execute("""
                SELECT *
                FROM users
                WHERE email = %s
                LIMIT 1
            """, (email,))

            user = cursor.fetchone()

            if user and check_password_hash(
                user["password_hash"], password
            ):
                session.clear()
                session["user_id"] = user["id"]
                session["user_name"] = user["name"]

                flash("Login successful.", "success")

                # Only allow safe, local redirects (blocks //evil.com).
                next_page = request.args.get("next", "")

                if next_page.startswith("/") and not next_page.startswith("//"):
                    return redirect(next_page)

                return redirect(url_for("profile"))

            flash("Invalid email or password.", "error")

        except mysql.connector.Error:
            app.logger.exception("Login database error")
            flash("Unable to log in. Please try again.", "error")

        finally:
            close_db(conn, cursor)

    return render_template("login.html")


# =========================================================
# USER LOGOUT
# =========================================================

@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("index"))


# =========================================================
# USER PROFILE
# =========================================================

@app.route("/profile")
@login_required
def profile():
    conn = None
    cursor = None

    user = None
    user_bookings = []

    try:
        conn = get_db()
        cursor = conn.cursor(dictionary=True)

        cursor.execute("""
            SELECT id, name, email, created_at
            FROM users
            WHERE id = %s
        """, (session["user_id"],))

        user = cursor.fetchone()

        if not user:
            session.clear()
            flash("User account not found. Please log in again.", "error")
            return redirect(url_for("login"))

        cursor.execute("""
            SELECT
                b.*,
                r.room_name,
                r.room_type,
                r.image
            FROM bookings b
            LEFT JOIN rooms r ON b.room_id = r.id
            WHERE b.user_id = %s
            ORDER BY b.created_at DESC
        """, (session["user_id"],))

        user_bookings = cursor.fetchall()

    except mysql.connector.Error:
        app.logger.exception("Profile database error")
        flash("Unable to load your profile.", "error")

    finally:
        close_db(conn, cursor)

    return render_template(
        "profile.html",
        user=user,
        bookings=user_bookings
    )


# =========================================================
# ROOM BOOKING
# =========================================================

@app.route("/booking/<int:room_id>", methods=["GET", "POST"])
@login_required
def booking(room_id):
    conn = None
    cursor = None

    try:
        conn = get_db()
        cursor = conn.cursor(dictionary=True)

        cursor.execute("""
            SELECT
                r.*,
                c.name AS category_name
            FROM rooms r
            LEFT JOIN categories c ON r.category_id = c.id
            WHERE r.id = %s
        """, (room_id,))

        room = cursor.fetchone()

        if not room:
            flash("Room not found.", "error")
            return redirect(url_for("rooms"))

        if (room.get("status") or "").lower() != "available":
            flash("This room is currently unavailable.", "error")
            return redirect(url_for("rooms"))

        room["gallery_images"] = []

        if room.get("image"):
            room["gallery_images"].append(room["image"])

        if request.method == "POST":

            guest_name = request.form.get("guest_name", "").strip()
            email = request.form.get("email", "").strip().lower()
            phone = request.form.get("phone", "").strip()

            check_in = request.form.get("check_in", "").strip()
            check_out = request.form.get("check_out", "").strip()

            guests = request.form.get("guests", type=int)

            special_requests = request.form.get(
                "special_requests", ""
            ).strip()

            # Validate guest details
            if not guest_name or not email or not phone:
                flash("Please complete your personal details.", "error")
                return redirect(url_for("booking", room_id=room_id))

            if not re.match(EMAIL_REGEX, email):
                flash("Please enter a valid email address.", "error")
                return redirect(url_for("booking", room_id=room_id))

            if not re.match(r"^[0-9]{10}$", phone):
                flash("Please enter a valid 10-digit phone number.", "error")
                return redirect(url_for("booking", room_id=room_id))

            if not guests or guests < 1:
                flash("Please select a valid number of guests.", "error")
                return redirect(url_for("booking", room_id=room_id))

            if guests > int(room["capacity"]):
                flash(
                    f"This room allows a maximum of {room['capacity']} guests.",
                    "error"
                )
                return redirect(url_for("booking", room_id=room_id))

            # Validate dates
            try:
                check_in_date = datetime.strptime(
                    check_in, "%Y-%m-%d"
                ).date()

                check_out_date = datetime.strptime(
                    check_out, "%Y-%m-%d"
                ).date()

            except ValueError:
                flash(
                    "Please select valid check-in and check-out dates.",
                    "error"
                )
                return redirect(url_for("booking", room_id=room_id))

            if check_in_date < date.today():
                flash("Check-in date cannot be in the past.", "error")
                return redirect(url_for("booking", room_id=room_id))

            if check_out_date <= check_in_date:
                flash("Check-out must be after check-in.", "error")
                return redirect(url_for("booking", room_id=room_id))

            # Check room availability for selected dates
            cursor.execute("""
                SELECT id
                FROM bookings
                WHERE room_id = %s
                  AND booking_status IN ('pending', 'confirmed')
                  AND check_in < %s
                  AND check_out > %s
                LIMIT 1
            """, (
                room_id,
                check_out_date,
                check_in_date
            ))

            if cursor.fetchone():
                flash(
                    "This room is already booked for the selected dates. "
                    "Please choose different dates.",
                    "error"
                )
                return redirect(url_for("booking", room_id=room_id))

            # Calculate booking amount
            nights = (check_out_date - check_in_date).days

            price_per_night = Decimal(str(room["price_per_night"]))

            total_price = (
                price_per_night * nights
            ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

            # Save booking
            cursor.execute("""
                INSERT INTO bookings (
                    user_id,
                    room_id,
                    check_in,
                    check_out,
                    guests,
                    total_price,
                    booking_status,
                    payment_status
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """, (
                session["user_id"],
                room_id,
                check_in_date,
                check_out_date,
                guests,
                total_price,
                "pending",
                "unpaid"
            ))

            booking_id = cursor.lastrowid

            conn.commit()

            # Redirect customer to payment page
            return redirect(
                url_for("payment_page", booking_id=booking_id)
            )

        return render_template(
            "booking.html",
            room=room,
            today=date.today().isoformat(),
            tomorrow=(date.today() + timedelta(days=1)).isoformat()
        )

    except mysql.connector.Error:
        if conn:
            conn.rollback()

        app.logger.exception("Booking database error")

        flash(
            "Unable to process your booking. Please try again.",
            "error"
        )

        return redirect(url_for("rooms"))

    finally:
        close_db(conn, cursor)


@app.route("/cancel-booking/<int:booking_id>", methods=["POST"])
def cancel_booking(booking_id):

    if "user_id" not in session:
        flash("Please login first.", "error")
        return redirect(url_for("login"))

    conn = None
    cursor = None

    try:
        # Connect to StayEase database
        conn = mysql.connector.connect(
            host=os.getenv("DB_HOST", "127.0.0.1"),
            port=int(os.getenv("DB_PORT", "3306")),
            user=os.getenv("DB_USER", "root"),
            password=os.getenv("DB_PASSWORD", ""),
            database=os.getenv("DB_NAME", "stayease_db")
        )

        cursor = conn.cursor(dictionary=True)

        # Check booking ownership and current status
        cursor.execute("""
            SELECT id, booking_status, payment_status
            FROM bookings
            WHERE id = %s AND user_id = %s
            FOR UPDATE
        """, (booking_id, session["user_id"]))

        booking = cursor.fetchone()

        if not booking:
            flash("Booking not found.", "error")
            return redirect(url_for("profile"))

        status = (booking["booking_status"] or "").strip().lower()

        if status in ("cancelled", "completed", "checked_in"):
            flash("This booking cannot be cancelled.", "error")
            return redirect(url_for("profile"))

        # Cancel booking
        cursor.execute("""
            UPDATE bookings
            SET booking_status = 'cancelled'
            WHERE id = %s AND user_id = %s
        """, (booking_id, session["user_id"]))

        conn.commit()

        flash("Booking cancelled successfully.", "success")

    except Exception as e:

        if conn and conn.is_connected():
            conn.rollback()

        print("CANCEL BOOKING ERROR:", str(e))

        flash("Unable to cancel booking. Please try again.", "error")

    finally:

        if cursor:
            cursor.close()

        if conn and conn.is_connected():
            conn.close()

    return redirect(url_for("profile"))


@app.route("/payment/<int:booking_id>", methods=["GET", "POST"])
@login_required
def payment_page(booking_id):

    conn = None
    cursor = None

    try:
        # Connect to MySQL
        conn = get_db()
        cursor = conn.cursor(dictionary=True)

        # Fetch booking belonging to logged-in customer
        cursor.execute("""
            SELECT
                b.*,
                r.room_name
            FROM bookings b
            JOIN rooms r ON b.room_id = r.id
            WHERE b.id = %s
              AND b.user_id = %s
            LIMIT 1
        """, (booking_id, session["user_id"]))

        booking = cursor.fetchone()

        if not booking:
            flash("Booking not found.", "error")
            return redirect(url_for("profile"))

        # Prevent payment if already paid
        if str(booking.get("payment_status", "")).lower() == "paid":
            flash("This booking has already been paid.", "info")
            return redirect(url_for("profile"))

        # Handle payment form submission
        if request.method == "POST":

            method = request.form.get(
                "payment_method", ""
            ).strip().lower()

            # ---------------------------------
            # CASH PAYMENT
            # ---------------------------------
            if method == "cash":

                cursor.execute("""
                    UPDATE bookings
                    SET payment_method = 'cash',
                        payment_status = 'unpaid'
                    WHERE id = %s
                      AND user_id = %s
                      AND payment_status != 'paid'
                """, (booking_id, session["user_id"]))

                conn.commit()

                flash(
                    "Pay at Hotel selected successfully.",
                    "success"
                )

                return redirect(url_for("profile"))

            # ---------------------------------
            # RAZORPAY PAYMENT
            # ---------------------------------
            elif method == "razorpay":

                # Read Razorpay credentials
                key_id = os.getenv("RAZORPAY_KEY_ID")
                key_secret = os.getenv("RAZORPAY_KEY_SECRET")

                if not key_id or not key_secret:
                    raise RuntimeError(
                        "Razorpay credentials are missing. "
                        "Check your .env file."
                    )

                # Initialize Razorpay
                client = razorpay.Client(
                    auth=(key_id, key_secret)
                )

                # Convert rupees into paise
                total_price = Decimal(
                    str(booking["total_price"])
                )

                amount = int(
                    (total_price * Decimal("100")).quantize(
                        Decimal("1"),
                        rounding=ROUND_HALF_UP
                    )
                )

                if amount <= 0:
                    flash("Invalid booking amount.", "error")
                    return redirect(
                        url_for(
                            "payment_page",
                            booking_id=booking_id
                        )
                    )

                # Create Razorpay order
                order_data = {
                    "amount": amount,
                    "currency": "INR",
                    "receipt": f"booking_{booking_id}",
                    "notes": {
                        "booking_id": str(booking_id),
                        "customer_id": str(session["user_id"])
                    }
                }

                order = client.order.create(
                    data=order_data
                )

                order_id = order.get("id")

                if not order_id:
                    raise RuntimeError(
                        "Razorpay did not return an order ID."
                    )

                # Save order ID in database
                cursor.execute("""
                    UPDATE bookings
                    SET payment_method = 'razorpay',
                        razorpay_order_id = %s
                    WHERE id = %s
                      AND user_id = %s
                      AND payment_status != 'paid'
                """, (
                    order_id,
                    booking_id,
                    session["user_id"]
                ))

                if cursor.rowcount != 1:
                    raise RuntimeError(
                        "Unable to save Razorpay order ID."
                    )

                conn.commit()

                # Update local booking data
                booking["payment_method"] = "razorpay"
                booking["razorpay_order_id"] = order_id

                # Render payment page
                return render_template(
                    "payment.html",
                    booking=booking,
                    razorpay_key_id=key_id,
                    razorpay_order_id=order_id,
                    amount=amount
                )

            else:
                flash(
                    "Please select a valid payment method.",
                    "error"
                )

        # Normal GET request
        return render_template(
            "payment.html",
            booking=booking,
            razorpay_key_id=None,
            razorpay_order_id=None,
            amount=None
        )

    except Exception as e:

        if conn and conn.is_connected():
            conn.rollback()

        # Print actual error in VS Code terminal
        app.logger.exception(
            "PAYMENT PAGE ERROR | Booking ID: %s | Error: %s",
            booking_id,
            str(e)
        )

        flash(
            "Unable to process payment. "
            "Check the Flask terminal for the actual error.",
            "error"
        )

        return redirect(url_for("profile"))

    finally:

        if cursor:
            cursor.close()

        if conn and conn.is_connected():
            conn.close()


@app.route("/payment/verify", methods=["POST"])
@login_required
def verify_payment():

    data = request.get_json(silent=True) or {}

    booking_id = data.get("booking_id")
    payment_id = data.get("razorpay_payment_id")
    order_id = data.get("razorpay_order_id")
    signature = data.get("razorpay_signature")

    # Validate received payment details
    if not all([booking_id, payment_id, order_id, signature]):
        return jsonify({
            "success": False,
            "message": "Payment details are incomplete."
        }), 400

    try:
        booking_id = int(booking_id)
    except (ValueError, TypeError):
        return jsonify({
            "success": False,
            "message": "Invalid booking ID."
        }), 400

    conn = None
    cursor = None

    try:
        conn = get_db()
        cursor = conn.cursor(dictionary=True)

        # Lock booking while verifying payment
        cursor.execute("""
            SELECT
                id,
                user_id,
                total_price,
                payment_status,
                razorpay_order_id
            FROM bookings
            WHERE id = %s AND user_id = %s
            LIMIT 1
            FOR UPDATE
        """, (booking_id, session["user_id"]))

        booking = cursor.fetchone()

        if not booking:
            conn.rollback()
            return jsonify({
                "success": False,
                "message": "Booking not found."
            }), 404

        # Check Razorpay order ID
        if booking["razorpay_order_id"] != order_id:
            conn.rollback()
            return jsonify({
                "success": False,
                "message": "Invalid Razorpay order ID."
            }), 400

        # Already paid
        if booking["payment_status"] == "paid":
            conn.commit()
            return jsonify({
                "success": True,
                "message": "Booking is already paid."
            })

        # Calculate expected amount in paise
        from decimal import Decimal, ROUND_HALF_UP

        expected_amount = int(
            (Decimal(str(booking["total_price"])) * 100)
            .quantize(Decimal("1"), rounding=ROUND_HALF_UP)
        )

        # Get Razorpay client
        client = get_razorpay_client()

        # Verify payment signature
        client.utility.verify_payment_signature({
            "razorpay_order_id": order_id,
            "razorpay_payment_id": payment_id,
            "razorpay_signature": signature
        })

        # Fetch payment details from Razorpay
        payment = client.payment.fetch(payment_id)

        # Verify order ID
        if payment.get("order_id") != order_id:
            conn.rollback()
            return jsonify({
                "success": False,
                "message": "Payment does not match this booking."
            }), 400

        # Verify payment amount
        if int(payment.get("amount", 0)) != expected_amount:
            conn.rollback()
            return jsonify({
                "success": False,
                "message": "Payment amount does not match booking amount."
            }), 400

        # Verify currency
        if payment.get("currency") != "INR":
            conn.rollback()
            return jsonify({
                "success": False,
                "message": "Invalid payment currency."
            }), 400

        # Payment must be captured
        if payment.get("status") != "captured":
            conn.rollback()
            return jsonify({
                "success": False,
                "message": (
                    "Payment is not captured yet. "
                    "Please try again or contact support."
                )
            }), 400

        # Update booking only after successful verification
        cursor.execute("""
            UPDATE bookings
            SET
                payment_status = 'paid',
                payment_method = 'razorpay',
                razorpay_payment_id = %s
            WHERE
                id = %s
                AND user_id = %s
                AND razorpay_order_id = %s
        """, (
            payment_id,
            booking_id,
            session["user_id"],
            order_id
        ))

        if cursor.rowcount != 1:
            conn.rollback()
            return jsonify({
                "success": False,
                "message": "Unable to update booking payment status."
            }), 400

        conn.commit()

        app.logger.info(
            "Payment verified successfully. Booking ID: %s, Payment ID: %s",
            booking_id,
            payment_id
        )

        return jsonify({
            "success": True,
            "message": "Payment successfully verified."
        }), 200

    except razorpay.errors.SignatureVerificationError:

        if conn:
            conn.rollback()

        app.logger.exception("Razorpay signature verification failed")

        return jsonify({
            "success": False,
            "message": "Invalid payment signature."
        }), 400

    except Exception:

        if conn:
            conn.rollback()

        app.logger.exception("PAYMENT VERIFICATION ERROR")

        return jsonify({
            "success": False,
            "message": "Unable to verify payment. Check Flask terminal."
        }), 500

    finally:

        if cursor:
            cursor.close()

        if conn and conn.is_connected():
            conn.close()


def get_razorpay_client():
    return razorpay.Client(
        auth=(
            os.getenv("RAZORPAY_KEY_ID"),
            os.getenv("RAZORPAY_KEY_SECRET")
        )
    )

# =========================================================
# ADMIN LOGIN
# =========================================================

@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if "admin_id" in session:
        return redirect(url_for("admin_dashboard"))

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not email or not password:
            flash("Please enter your email and password.", "error")
            return redirect(url_for("admin_login"))

        conn = None
        cursor = None

        try:
            conn = get_db()
            cursor = conn.cursor(dictionary=True)

            cursor.execute("""
                SELECT *
                FROM admins
                WHERE email = %s
                LIMIT 1
            """, (email,))

            admin = cursor.fetchone()

            if admin and check_password_hash(
                admin["password_hash"], password
            ):
                session.clear()
                session["admin_id"] = admin["id"]
                session["admin_name"] = admin["name"]

                flash("Admin login successful.", "success")
                return redirect(url_for("admin_dashboard"))

            flash("Invalid administrator credentials.", "error")

        except mysql.connector.Error:
            app.logger.exception("Admin login database error")
            flash("Unable to log in as administrator.", "error")

        finally:
            close_db(conn, cursor)

    # Uses the same login form as the customer login.
    return render_template("login.html")


# =========================================================
# ADMIN LOGOUT
# =========================================================

@app.route("/admin/logout")
@admin_required
def admin_logout():
    session.clear()
    flash("Administrator logged out successfully.", "success")
    return redirect(url_for("admin_login"))


# =========================================================
# ADMIN DASHBOARD
# FIX: the template was using a bare `revenue` variable, which
# was never passed in, causing:
#   jinja2.exceptions.UndefinedError: 'revenue' is undefined
# The values are now passed BOTH inside `stats` and as individual
# variables, so either style in dashboard.html will work.
# =========================================================

@app.route("/admin")
@admin_required
def admin_dashboard():
    conn = None
    cursor = None

    stats = {
        "total_users": 0,
        "total_rooms": 0,
        "total_bookings": 0,
        "total_revenue": 0
    }

    recent_bookings = []

    try:
        conn = get_db()
        cursor = conn.cursor(dictionary=True)

        # Total Customers
        cursor.execute("SELECT COUNT(*) AS total FROM users")
        stats["total_users"] = cursor.fetchone()["total"]

        # Total Rooms
        cursor.execute("SELECT COUNT(*) AS total FROM rooms")
        stats["total_rooms"] = cursor.fetchone()["total"]

        # Total Bookings
        cursor.execute("SELECT COUNT(*) AS total FROM bookings")
        stats["total_bookings"] = cursor.fetchone()["total"]

        # Total Paid Revenue
        cursor.execute("""
            SELECT COALESCE(SUM(total_price), 0) AS revenue
            FROM bookings
            WHERE payment_status = 'paid'
        """)
        stats["total_revenue"] = float(
            cursor.fetchone()["revenue"] or 0
        )

        # Recent Bookings with Customer and Room Names
        cursor.execute("""
            SELECT
                b.*,
                u.name AS customer_name,
                u.email AS user_email,
                r.room_name AS room_name
            FROM bookings b
            LEFT JOIN users u
                ON b.user_id = u.id
            LEFT JOIN rooms r
                ON b.room_id = r.id
            ORDER BY b.created_at DESC
            LIMIT 10
        """)

        recent_bookings = cursor.fetchall()

    except mysql.connector.Error:
        app.logger.exception("Admin dashboard database error")
        flash("Unable to load dashboard information.", "error")

    finally:
        close_db(conn, cursor)

    return render_template(
        "admin/dashboard.html",
        stats=stats,
        recent_bookings=recent_bookings,
        revenue=stats["total_revenue"],
        total_revenue=stats["total_revenue"],
        total_users=stats["total_users"],
        total_rooms=stats["total_rooms"],
        total_bookings=stats["total_bookings"],
        bookings=recent_bookings
    )


# =========================================================
# ADMIN USER MANAGEMENT
# =========================================================


@app.route("/admin/users")
@admin_required
def admin_users():
    conn = None
    cursor = None

    users = []
    search = request.args.get("q", "").strip()

    try:
        conn = get_db()
        cursor = conn.cursor(dictionary=True)

        query = """
            SELECT
                u.id,
                u.name,
                u.email,
                u.created_at,
                COUNT(b.id) AS booking_count
            FROM users u
            LEFT JOIN bookings b
                ON u.id = b.user_id
        """

        params = []

        if search:
            query += """
                WHERE u.name LIKE %s
                   OR u.email LIKE %s
            """
            value = f"%{search}%"
            params.extend([value, value])

        query += """
            GROUP BY
                u.id,
                u.name,
                u.email,
                u.created_at
            ORDER BY u.id DESC
        """

        cursor.execute(query, tuple(params))
        users = cursor.fetchall()

    except mysql.connector.Error:
        app.logger.exception("Admin users database error")
        flash("Unable to load users.", "error")

    finally:
        close_db(conn, cursor)

    return render_template(
        "admin/users.html",
        users=users,
        search=search
    )


# =========================================================
# ADMIN CATEGORY MANAGEMENT
# =========================================================

@app.route("/admin/categories", methods=["GET", "POST"])
@admin_required
def admin_categories():
    conn = None
    cursor = None

    categories = []

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        description = request.form.get("description", "").strip()

        if not name:
            flash("Category name is required.", "error")
            return redirect(url_for("admin_categories"))

        try:
            conn = get_db()
            cursor = conn.cursor()

            cursor.execute("""
                INSERT INTO categories (name, description)
                VALUES (%s, %s)
            """, (name, description))

            conn.commit()
            flash("Category added successfully.", "success")

        except mysql.connector.Error:
            if conn:
                conn.rollback()

            app.logger.exception("Add category database error")
            flash("Unable to add category.", "error")

        finally:
            close_db(conn, cursor)

        return redirect(url_for("admin_categories"))

    try:
        conn = get_db()
        cursor = conn.cursor(dictionary=True)

        cursor.execute("""
            SELECT *
            FROM categories
            ORDER BY id DESC
        """)

        categories = cursor.fetchall()

    except mysql.connector.Error:
        app.logger.exception("Categories database error")
        flash("Unable to load categories.", "error")

    finally:
        close_db(conn, cursor)

    return render_template(
        "admin/categories.html",
        categories=categories
    )


# =========================================================
# ADMIN EDIT CATEGORY
# =========================================================

@app.route(
    "/admin/categories/edit/<int:category_id>",
    methods=["GET", "POST"]
)
@admin_required
def admin_edit_category(category_id):
    conn = None
    cursor = None

    try:
        conn = get_db()
        cursor = conn.cursor(dictionary=True)

        if request.method == "POST":
            name = request.form.get("name", "").strip()
            description = request.form.get("description", "").strip()

            if not name:
                flash("Category name is required.", "error")
                return redirect(
                    url_for("admin_edit_category", category_id=category_id)
                )

            cursor.execute("""
                UPDATE categories
                SET name = %s, description = %s
                WHERE id = %s
            """, (name, description, category_id))

            conn.commit()

            flash("Category updated successfully.", "success")
            return redirect(url_for("admin_categories"))

        cursor.execute("""
            SELECT *
            FROM categories
            WHERE id = %s
        """, (category_id,))

        category = cursor.fetchone()

        if not category:
            flash("Category not found.", "error")
            return redirect(url_for("admin_categories"))

        return render_template(
            "admin/edit_category.html",
            category=category
        )

    except mysql.connector.Error:
        if conn:
            conn.rollback()

        app.logger.exception("Edit category database error")
        flash("Unable to update category.", "error")
        return redirect(url_for("admin_categories"))

    finally:
        close_db(conn, cursor)


# =========================================================
# ADMIN DELETE CATEGORY
# =========================================================

@app.route(
    "/admin/categories/delete/<int:category_id>",
    methods=["POST"]
)
@admin_required
def admin_delete_category(category_id):
    conn = None
    cursor = None

    try:
        conn = get_db()
        cursor = conn.cursor()

        cursor.execute("""
            DELETE FROM categories
            WHERE id = %s
        """, (category_id,))

        conn.commit()

        if cursor.rowcount:
            flash("Category deleted successfully.", "success")
        else:
            flash("Category not found.", "error")

    except mysql.connector.Error:
        if conn:
            conn.rollback()

        app.logger.exception("Delete category database error")
        flash(
            "Unable to delete category. It may be linked to existing rooms.",
            "error"
        )

    finally:
        close_db(conn, cursor)

    return redirect(url_for("admin_categories"))

def save_room_image(image_file):
    if not image_file or not image_file.filename:
        return None

    filename = secure_filename(image_file.filename)

    if "." not in filename:
        raise ValueError("Invalid image filename.")

    extension = filename.rsplit(".", 1)[1].lower()

    allowed_extensions = {"jpg", "jpeg", "png", "webp"}

    if extension not in allowed_extensions:
        raise ValueError(
            "Only JPG, JPEG, PNG and WEBP images are allowed."
        )

    upload_folder = os.path.join(
        app.root_path,
        "static",
        "uploads",
        "rooms"
    )

    os.makedirs(upload_folder, exist_ok=True)

    unique_filename = f"{uuid.uuid4().hex}.{extension}"

    image_path = os.path.join(
        upload_folder,
        unique_filename
    )

    image_file.save(image_path)

    return f"uploads/rooms/{unique_filename}"

# =========================================================
# ADMIN ROOM MANAGEMENT - ADD + CATEGORY FILTER + SEARCH
# =========================================================
@app.route("/admin/rooms", methods=["GET", "POST"])
@admin_required
def admin_rooms():

    conn = None
    cursor = None

    try:
        conn = get_db()
        cursor = conn.cursor(dictionary=True)

        if request.method == "POST":

            room_name = request.form.get(
                "room_name", ""
            ).strip()

            room_type = request.form.get(
                "room_type", ""
            ).strip()

            category_id = request.form.get(
                "category_id", type=int
            )

            description = request.form.get(
                "description", ""
            ).strip()

            price = request.form.get(
                "price_per_night", type=float
            )

            capacity = request.form.get(
                "capacity", type=int
            )

            status = request.form.get(
                "status", "available"
            ).strip().lower()

            image_file = request.files.get("image_file")

            # Validate required fields
            if (
                not room_name
                or not category_id
                or price is None
                or capacity is None
            ):
                flash(
                    "Please fill all required fields.",
                    "error"
                )

                return redirect(url_for("admin_rooms"))

            if price <= 0 or capacity < 1:
                flash(
                    "Price and capacity must be greater than zero.",
                    "error"
                )

                return redirect(url_for("admin_rooms"))

            # Correct database status values
            if status not in ("available", "maintenance"):
                status = "available"

            # Verify category
            cursor.execute(
                """
                SELECT id, name
                FROM categories
                WHERE id = %s
                """,
                (category_id,)
            )

            category = cursor.fetchone()

            if not category:
                flash(
                    "Selected category does not exist.",
                    "error"
                )

                return redirect(url_for("admin_rooms"))

            if not room_type:
                room_type = category["name"]

            # Upload image
            image = save_room_image(image_file) or ""

            # Insert room
            cursor.execute(
                """
                INSERT INTO rooms (
                    room_name,
                    room_type,
                    category_id,
                    description,
                    price_per_night,
                    capacity,
                    image,
                    status
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    room_name,
                    room_type,
                    category_id,
                    description,
                    price,
                    capacity,
                    image,
                    status
                )
            )

            conn.commit()

            flash(
                "Room added successfully.",
                "success"
            )

            return redirect(url_for("admin_rooms"))

        # Load categories
        cursor.execute(
            """
            SELECT id, name
            FROM categories
            ORDER BY name ASC
            """
        )

        categories = cursor.fetchall()

        # Filters
        selected_category = request.args.get(
            "category_id", "All"
        ).strip()

        search = request.args.get(
            "search", ""
        ).strip()

        # Load rooms
        query = """
            SELECT
                r.*,
                c.name AS category_name
            FROM rooms r
            LEFT JOIN categories c
                ON r.category_id = c.id
            WHERE 1=1
        """

        params = []

        if selected_category and selected_category != "All":

            query += " AND r.category_id = %s"
            params.append(selected_category)

        if search:

            query += """
                AND (
                    r.room_name LIKE %s
                    OR r.room_type LIKE %s
                    OR r.description LIKE %s
                )
            """

            search_value = f"%{search}%"

            params.extend([
                search_value,
                search_value,
                search_value
            ])

        query += " ORDER BY r.id DESC"

        cursor.execute(query, tuple(params))

        rooms_list = cursor.fetchall()

        return render_template(
            "admin/rooms.html",
            rooms=rooms_list,
            categories=categories,
            selected_category=selected_category,
            search=search
        )

    except Exception as e:

        if conn:
            conn.rollback()

        app.logger.exception("ADMIN ROOMS ERROR: %s", e)

        flash(
            "Unable to process rooms. Check the Flask terminal.",
            "error"
        )

        return redirect(url_for("admin_dashboard"))

    finally:
        close_db(conn, cursor)
# =========================================================
# ADMIN EDIT ROOM
# =========================================================

@app.route(
    "/admin/rooms/edit/<int:room_id>",
    methods=["GET", "POST"]
)
@admin_required
def admin_edit_room(room_id):

    conn = None
    cursor = None

    try:
        conn = get_db()
        cursor = conn.cursor(dictionary=True)

        # Get existing room
        cursor.execute(
            "SELECT * FROM rooms WHERE id = %s",
            (room_id,)
        )

        room = cursor.fetchone()

        if not room:
            flash("Room not found.", "error")
            return redirect(url_for("admin_rooms"))

        # Load categories
        cursor.execute("""
            SELECT id, name
            FROM categories
            ORDER BY name ASC
        """)

        categories = cursor.fetchall()

        if request.method == "GET":
            return render_template(
                "admin/edit_room.html",
                room=room,
                categories=categories
            )

        # Get submitted values
        room_name = request.form.get(
            "room_name", ""
        ).strip()

        room_type = request.form.get(
            "room_type", ""
        ).strip()

        category_id = request.form.get(
            "category_id", type=int
        )

        description = request.form.get(
            "description", ""
        ).strip()

        price = request.form.get(
            "price_per_night", type=float
        )

        capacity = request.form.get(
            "capacity", type=int
        )

        status = request.form.get(
            "status", "available"
        ).strip().lower()

        image_file = request.files.get("image_file")

        # Validate input
        if not room_name or not category_id:
            flash("Room name and category are required.", "error")
            return redirect(url_for("admin_rooms"))

        if price is None or price <= 0:
            flash("Enter a valid room price.", "error")
            return redirect(url_for("admin_rooms"))

        if capacity is None or capacity < 1:
            flash("Enter a valid room capacity.", "error")
            return redirect(url_for("admin_rooms"))

        if status not in ("available", "maintenance"):
            flash("Invalid room status.", "error")
            return redirect(url_for("admin_rooms"))

        # Verify category
        cursor.execute("""
            SELECT id, name
            FROM categories
            WHERE id = %s
        """, (category_id,))

        category = cursor.fetchone()

        if not category:
            flash("Selected category does not exist.", "error")
            return redirect(url_for("admin_rooms"))

        if not room_type:
            room_type = category["name"]

        # Preserve old image
        image = room.get("image") or ""

        # Upload replacement image only if selected
        if image_file and image_file.filename:
            new_image = save_room_image(image_file)

            if new_image:
                image = new_image

        # Update room information
        cursor.execute("""
            UPDATE rooms
            SET
                room_name = %s,
                room_type = %s,
                category_id = %s,
                description = %s,
                price_per_night = %s,
                capacity = %s,
                image = %s,
                status = %s
            WHERE id = %s
        """, (
            room_name,
            room_type,
            category_id,
            description,
            price,
            capacity,
            image,
            status,
            room_id
        ))

        conn.commit()

        flash("Room updated successfully.", "success")

        return redirect(url_for("admin_rooms"))

    except Exception as e:

        if conn:
            conn.rollback()

        print("\n========== EDIT ROOM ERROR ==========")
        print("Room ID:", room_id)
        print("Error:", repr(e))
        app.logger.exception("EDIT ROOM ERROR")
        print("=====================================\n")

        flash(
            f"Unable to edit room: {str(e)}",
            "error"
        )

        return redirect(url_for("admin_rooms"))

    finally:
        close_db(conn, cursor)
# =========================================================
# ADMIN DELETE ROOM
# =========================================================

@app.route(
    "/admin/rooms/delete/<int:room_id>",
    methods=["POST"]
)
@admin_required
def admin_delete_room(room_id):

    conn = None
    cursor = None

    try:
        conn = get_db()
        cursor = conn.cursor()

        cursor.execute(
            "DELETE FROM rooms WHERE id = %s",
            (room_id,)
        )

        if cursor.rowcount == 0:
            flash("Room not found.", "error")
        else:
            conn.commit()
            flash(
                "Room deleted successfully.",
                "success"
            )

    except Exception as e:

        if conn:
            conn.rollback()

        app.logger.exception("DELETE ROOM ERROR: %s", e)

        flash(
            "Unable to delete room. Check whether it has existing bookings.",
            "error"
        )

    finally:
        close_db(conn, cursor)

    return redirect(url_for("admin_rooms"))

# =========================================================
# ADMIN BOOKING MANAGEMENT
# =========================================================


@app.route("/admin/bookings", methods=["GET", "POST"])
@admin_required
def admin_bookings():
    conn = None
    cursor = None
    bookings_list = []

    # Handle dropdown updates
    if request.method == "POST":
        booking_id = request.form.get("booking_id", type=int)
        update_type = request.form.get("update_type", "").strip()

        if not booking_id:
            flash("Invalid booking ID.", "error")
            return redirect(url_for("admin_bookings"))

        try:
            conn = get_db()
            cursor = conn.cursor()

            # Update Payment Status
            if update_type == "payment":
                payment_status = request.form.get(
                    "payment_status", ""
                ).strip().lower()

                allowed_payment_statuses = ("paid", "unpaid")

                if payment_status not in allowed_payment_statuses:
                    flash("Invalid payment status.", "error")
                    return redirect(url_for("admin_bookings"))

                cursor.execute("""
                    UPDATE bookings
                    SET payment_status = %s
                    WHERE id = %s
                """, (payment_status, booking_id))

                conn.commit()

                if cursor.rowcount:
                    flash(
                        "Payment status updated successfully.",
                        "success"
                    )
                else:
                    flash(
                        "Booking not found or payment status unchanged.",
                        "warning"
                    )

            # Update Booking Status
            elif update_type == "booking":
                booking_status = request.form.get(
                    "booking_status", ""
                ).strip().lower()

                allowed_booking_statuses = (
                    "pending",
                    "confirmed",
                    "cancelled",
                    "completed"
                )

                if booking_status not in allowed_booking_statuses:
                    flash("Invalid booking status.", "error")
                    return redirect(url_for("admin_bookings"))

                cursor.execute("""
                    UPDATE bookings
                    SET booking_status = %s
                    WHERE id = %s
                """, (booking_status, booking_id))

                conn.commit()

                if cursor.rowcount:
                    flash(
                        "Booking status updated successfully.",
                        "success"
                    )
                else:
                    flash(
                        "Booking not found or booking status unchanged.",
                        "warning"
                    )

            else:
                flash("Invalid update request.", "error")

        except mysql.connector.Error:
            if conn:
                conn.rollback()

            app.logger.exception("Update booking database error")
            flash("Unable to update booking information.", "error")

        finally:
            close_db(conn, cursor)

        return redirect(url_for("admin_bookings"))

    # Load all bookings
    try:
        conn = get_db()
        cursor = conn.cursor(dictionary=True)

        cursor.execute("""
            SELECT
                b.*,
                u.name AS customer_name,
                u.email AS email,
                r.room_name,
                r.room_type
            FROM bookings b
            LEFT JOIN users u ON b.user_id = u.id
            LEFT JOIN rooms r ON b.room_id = r.id
            ORDER BY b.created_at DESC
        """)

        bookings_list = cursor.fetchall()

    except mysql.connector.Error:
        app.logger.exception("Admin bookings database error")
        flash("Unable to load bookings.", "error")

    finally:
        close_db(conn, cursor)

    return render_template(
        "admin/bookings.html",
        bookings=bookings_list
    )


# =========================================================
# ERROR HANDLERS
# =========================================================

@app.errorhandler(404)
def page_not_found(error):
    return render_template("404.html"), 404


@app.errorhandler(500)
def internal_server_error(error):
    app.logger.exception("Internal server error")
    return render_template("500.html"), 500


@app.route("/admin/contact-messages")
@admin_required
def admin_contact_messages():

    conn = None
    cursor = None

    messages = []
    total_messages = 0
    unread_messages = 0

    try:
        conn = get_db()
        cursor = conn.cursor(dictionary=True)

        cursor.execute("""
            SELECT *
            FROM contact_messages
            ORDER BY created_at DESC
        """)

        messages = cursor.fetchall()

        total_messages = len(messages)

        cursor.execute("""
            SELECT COUNT(*) AS total
            FROM contact_messages
            WHERE status = 'unread'
        """)

        unread_messages = cursor.fetchone()["total"]

        return render_template(
            "admin/contact_messages.html",
            messages=messages,
            total_messages=total_messages,
            unread_messages=unread_messages
        )

    except Exception:
        app.logger.exception("ADMIN CONTACT MESSAGES ERROR")
        flash("Unable to load contact messages.", "error")
        return redirect(url_for("admin_dashboard"))

    finally:
        if cursor:
            cursor.close()

        if conn and conn.is_connected():
            conn.close()



@app.route(
    "/admin/contact-messages/read/<int:message_id>",
    methods=["POST"]
)
@admin_required
def admin_mark_contact_read(message_id):

    conn = None
    cursor = None

    try:
        conn = get_db()
        cursor = conn.cursor()

        cursor.execute("""
            UPDATE contact_messages
            SET status = 'read'
            WHERE id = %s
        """, (message_id,))

        conn.commit()

        flash("Message marked as read.", "success")

    except Exception:
        if conn:
            conn.rollback()

        app.logger.exception("MARK CONTACT MESSAGE ERROR")
        flash("Unable to update message.", "error")

    finally:
        if cursor:
            cursor.close()

        if conn and conn.is_connected():
            conn.close()

    return redirect(url_for("admin_contact_messages"))



# =========================================================
# RUN APPLICATION
# =========================================================

if __name__ == "__main__":
    app.run(
        debug=os.getenv("FLASK_DEBUG", "True").lower() == "true",
        host="127.0.0.1",
        port=5000
    )