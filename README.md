# 🏨 StayEase – Hotel Booking Management System

**StayEase** is a modern, responsive hotel booking web application developed using Python Flask and MySQL. It provides an easy platform for customers to explore hotel rooms, check availability, make reservations, and manage their bookings.

The system also includes an admin dashboard for managing hotel rooms, categories, users, bookings, and payments.

## ✨ Features

### 👤 User Module
- User Registration and Login
- Secure Authentication
- Browse Available Hotel Rooms
- Search and Filter Rooms
- View Room Details and Images
- Online Room Booking
- Manage User Profile
- View Booking History
- Cancel Bookings
- Customer Reviews and Feedback

### 🔐 Admin Module
- Admin Login
- Admin Dashboard
- Manage Users
- Add, Update and Delete Rooms
- Manage Room Categories
- Manage Hotel Bookings
- Update Booking Status
- Manage Payment Status
- Monitor Reservations

### 💳 Payment Module
- Razorpay Payment Gateway Integration
- Online Payment Processing
- Payment Status Management

## 🛠️ Technologies Used

| Technology | Description |
|---|---|
| Python | Backend Programming |
| Flask | Web Framework |
| MySQL | Database |
| HTML5 | Website Structure |
| CSS3 | Styling |
| JavaScript | Interactive Features |
| Bootstrap | Responsive UI |
| Razorpay | Payment Gateway |

## 📂 Project Structure

```text
StayEase/
│
├── static/
│   ├── css/
│   ├── js/
│   └── images/
│
├── templates/
│   ├── index.html
│   ├── login.html
│   ├── register.html
│   ├── rooms.html
│   └── admin/
│
├── app.py
├── create_admin.py
├── requirements.txt
├── .env
├── .gitignore
└── README.md
```

## ⚙️ Installation and Setup

### 1. Clone the Repository

```bash
git clone https://github.com/YOUR-USERNAME/StayEase-Hotel-Booking-System.git
```

### 2. Open Project Directory

```bash
cd StayEase-Hotel-Booking-System
```

### 3. Create Virtual Environment

```bash
python -m venv .venv
```

### 4. Activate Virtual Environment

**Windows:**

```bash
.venv\Scripts\activate
```

### 5. Install Dependencies

```bash
pip install -r requirements.txt
```

### 6. Configure MySQL Database

- Start Apache and MySQL from XAMPP.
- Open phpMyAdmin.
- Create a database named `stayease_db`.
- Import the project's SQL database file, if provided.

### 7. Configure Environment Variables

Create a `.env` file and configure your database credentials and secret key.

```env
DB_HOST=127.0.0.1
DB_USER=root
DB_PASSWORD=
DB_NAME=stayease_db
SECRET_KEY=your-secret-key
```

Update the variable names according to your Flask application's configuration.

### 8. Run the Application

```bash
python app.py
```

Open your browser and visit:

```text
http://127.0.0.1:5000/
```

## 🎯 Project Objective

The main objective of StayEase is to simplify hotel reservations through an online platform that provides convenient room searching, booking management, and efficient administration.

## 🚀 Future Enhancements

- Email Booking Confirmations
- Advanced Room Recommendation System
- Improved Payment Integration
- Booking Analytics and Reports
- Mobile-Friendly Improvements

## 👨‍💻 Developer

**Project Name:** StayEase – Hotel Booking Management System

**Project Type:** Full Stack Web Development

**Backend:** Python Flask

**Database:** MySQL

---

⭐ If you find this project useful, don't forget to give it a star!

**Thank you for visiting StayEase!**
