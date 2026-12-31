# StayEase

StayEase is a responsive hotel booking management application built with Python, Flask, MySQL, Bootstrap, HTML, CSS and JavaScript. Guests can browse rooms, search availability, book and cancel stays, update their profiles, leave reviews and pay with Razorpay. The admin dashboard manages rooms, room categories, users, bookings and payment statuses.

## Requirements

- Python 3.10 or newer
- MySQL 8.0 or newer
- A Razorpay account for online payment (optional for local browsing and booking flows)

## Install

1. Clone this repository and enter the project folder.
2. Create and activate a virtual environment, then install dependencies:

   ```bash
   python -m venv .venv
   source .venv/bin/activate        # Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   ```

3. Create the database schema and initial room categories:

   ```bash
   mysql -u root -p < schema.sql
   ```

   The MySQL account configured below must have access to the `stayease` database. You can change the database name in `schema.sql` and set the same name in `MYSQL_DATABASE`.

4. Export the configuration before starting Flask:

   ```bash
   export SECRET_KEY="$(python -c 'import secrets; print(secrets.token_hex(32))')"
   export MYSQL_HOST=127.0.0.1
   export MYSQL_PORT=3306
   export MYSQL_USER=root
   export MYSQL_PASSWORD=your-mysql-password
   export MYSQL_DATABASE=stayease
   ```

   On Windows PowerShell, use `$env:SECRET_KEY = ...` and `$env:MYSQL_USER = ...` to set variables for the current terminal. `SECRET_KEY` must be a long, random value in any deployed environment. The application uses environment variables directly and does not require a `.env` file.

5. Create the first administrator account:

   ```bash
   export ADMIN_NAME="StayEase Admin"
   export ADMIN_EMAIL=admin@example.com
   export ADMIN_PASSWORD="a-long-unique-password"
   flask --app app create-admin
   ```

   The admin password must be at least 12 characters. The command can also promote or reset an existing account with that email.

6. Start the development server:

   ```bash
   flask --app app run
   ```

   Open <http://127.0.0.1:5000>, sign in with the admin account, add room categories if needed, then add rooms from **Admin → Rooms**.

## Razorpay payments

Set your Razorpay test or live credentials in the environment to enable checkout:

```bash
export RAZORPAY_KEY_ID=your_key_id
export RAZORPAY_KEY_SECRET=your_key_secret
```

Restart the application after changing credentials. Payment orders are created in INR; successful checkout signatures are verified on the server before the booking is confirmed. Keep the key secret private and use Razorpay test credentials while developing. Without payment credentials, guests can still create a pending booking, but online checkout will not be available.

## Configuration

| Variable | Default | Purpose |
| --- | --- | --- |
| `SECRET_KEY` | Random per process | Flask session signing key; set explicitly to persist sessions across restarts |
| `MYSQL_HOST` | `127.0.0.1` | MySQL server host |
| `MYSQL_PORT` | `3306` | MySQL server port |
| `MYSQL_USER` | `root` | Database user |
| `MYSQL_PASSWORD` | empty | Database password |
| `MYSQL_DATABASE` | `stayease` | Database name |
| `RAZORPAY_KEY_ID` | empty | Razorpay public key ID |
| `RAZORPAY_KEY_SECRET` | empty | Razorpay API/signature secret |
| `SESSION_COOKIE_SECURE` | `false` | Set to `true` when served exclusively over HTTPS |
| `FLASK_DEBUG` | `false` | Set to `true` only for local development |

## Security and deployment

Forms use session-backed CSRF protection, passwords are stored as Werkzeug password hashes, SQL statements use parameterized values, and admin routes enforce an admin role. Pending unpaid bookings hold availability for 30 minutes; confirmed bookings continue to block their dates. Configure HTTPS and a strong, persistent `SECRET_KEY` in production; set `SESSION_COOKIE_SECURE=true` behind HTTPS. Do not expose Flask's development server directly to the internet. Use a production WSGI server and a properly permissioned MySQL account for deployment.

Bootstrap and the web fonts are loaded from their CDNs; the app's own CSS and JavaScript are in `static/`.
