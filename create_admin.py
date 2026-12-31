
import os
import getpass
import mysql.connector

from dotenv import load_dotenv
from werkzeug.security import generate_password_hash

load_dotenv()


def create_admin():

    conn = None
    cursor = None

    try:
        conn = mysql.connector.connect(
            host=os.getenv("DB_HOST", "127.0.0.1"),
            port=int(os.getenv("DB_PORT", "3306")),
            user=os.getenv("DB_USER", "root"),
            password=os.getenv("DB_PASSWORD", ""),
            database=os.getenv("DB_NAME", "stayease_db")
        )

        print("\n===================================")
        print("     StayEase Admin Registration")
        print("===================================\n")

        name = input("Administrator name: ").strip()
        email = input("Administrator email: ").strip().lower()
        password = getpass.getpass("Administrator password: ")
        confirm_password = getpass.getpass("Confirm password: ")

        if not name:
            print("Error: Administrator name is required.")
            return

        if not email or "@" not in email:
            print("Error: Enter a valid email address.")
            return

        if len(password) < 5:
            print("Error: Password must contain at least 5 characters.")
            return

        if password != confirm_password:
            print("Error: Passwords do not match.")
            return

        password_hash = generate_password_hash(password)

        cursor = conn.cursor()

        # Check whether the email already exists
        cursor.execute(
            "SELECT id FROM admins WHERE email = %s",
            (email,)
        )

        existing_admin = cursor.fetchone()

        if existing_admin:
            print("Error: This administrator email already exists.")
            return

        # Create admin account
        cursor.execute("""
            INSERT INTO admins (name, email, password_hash)
            VALUES (%s, %s, %s)
        """, (name, email, password_hash))

        conn.commit()

        print("\nAdmin account created successfully!")
        print("Admin Name:", name)
        print("Admin Email:", email)
        print("Admin Login: http://127.0.0.1:5000/login")

    except mysql.connector.Error as error:
        if conn and conn.is_connected():
            conn.rollback()

        print("\nMySQL Error:", error)

    except ValueError as error:
        print("\nConfiguration Error:", error)

    finally:
        if cursor:
            cursor.close()

        if conn and conn.is_connected():
            conn.close()


if __name__ == "__main__":
    create_admin()
