# Serene Script

A secure and feature-rich digital diary platform where users can create, manage, and share their personal memories.

## Features

- User Authentication
- Diary Entry Management
- Privacy Controls
- Public Titles with Access Request System
- Sharing Features
- Search and Filter Functionality
- Custom Templates & Fonts
- PDF Export
- Premium Features with Payment Integration

## Setup Instructions

1. Clone the repository
2. Create a virtual environment:
   ```
   python -m venv venv
   ```
3. Activate the virtual environment:
   - Windows: `venv\Scripts\activate`
   - Unix/MacOS: `source venv/bin/activate`
4. Install dependencies:
   ```
   pip install -r requirements.txt
   ```
5. Run migrations:
   ```
   python manage.py makemigrations
   python manage.py migrate
   ```
6. Create a superuser:
   ```
   python manage.py createsuperuser
   ```
7. Run the development server:
   ```
   python manage.py runserver
   ```

## Environment Variables

Create a `.env` file in the root directory with the following variables:
```
SECRET_KEY=your_secret_key
DEBUG=True
STRIPE_PUBLIC_KEY=your_stripe_public_key
STRIPE_SECRET_KEY=your_stripe_secret_key
```

## Technology Stack

- Frontend: HTML, CSS
- Backend: Django (Python Framework)
- Database: SQLite (Development)
- Authentication: Django's built-in authentication system
- Payment Gateway: Stripe
- PDF Export: ReportLab/WeasyPrint 