# Let's Shyp - Hyperlocal Delivery Backend System

A Django REST Framework backend implementation for hyperlocal delivery booking and courier allocation system with intelligent auto-assignment, state machine-based order lifecycle, and concurrency-safe operations.

---

## 📋 Table of Contents

- [System Design Overview](#system-design-overview)
- [Key Features](#key-features)
- [Technology Stack](#technology-stack)
- [Project Structure](#project-structure)
- [Installation Guide](#installation-guide)
- [API Documentation](#api-documentation)
- [Testing Guide](#testing-guide)
- [Design Decisions](#design-decisions)
- [Future Improvements](#future-improvements)

---

## 🎯 System Design Overview

This system implements a **state machine-based order lifecycle** with **atomic courier assignment**. The auto-assignment logic uses database-level locking (`select_for_update()`) to prevent race conditions during concurrent order creation. **Manhattan distance calculation** ensures deterministic courier selection. Express orders enforce distance thresholds, while normal orders assign the nearest available courier. State transitions are validated against a predefined state graph, preventing invalid order progressions. The courier pool maintains real-time availability status, with automatic release upon order completion.

### Concurrency Handling

Race conditions are prevented using Django's `select_for_update()` within atomic transactions during courier assignment. This creates a **database-level lock** on available couriers, ensuring that concurrent requests cannot assign the same courier to multiple orders. The atomic transaction guarantees consistency across the entire assignment lifecycle.

### Production Scalability Improvement

Implement a **Redis-based distributed lock manager** with message queue (Celery/RabbitMQ) for asynchronous order processing. This would enable:
- Horizontal scaling of assignment workers
- Real-time courier location updates via WebSocket
- Efficient handling of thousands of concurrent bookings without database lock contention
- Background tasks for courier movement simulation and order progression
- Event-driven architecture for real-time notifications

---

## ✨ Key Features

### Core Functionality
- ✅ **Order Management** - Complete CRUD operations with auto-assignment
- ✅ **Courier Management** - Pool-based courier availability system
- ✅ **State Machine** - Strict order lifecycle enforcement
- ✅ **Auto-Assignment** - Intelligent nearest courier selection
- ✅ **Express Delivery** - Distance threshold validation
- ✅ **Concurrency Safety** - Database-level locking prevents race conditions
- ✅ **Location-Based Progression** - Auto-state updates based on courier proximity
- ✅ **Deterministic Distance** - Manhattan distance for consistent courier selection

### State Lifecycle
```
CREATED → ASSIGNED → PICKED_UP → IN_TRANSIT → DELIVERED
    ↓         ↓          ↓           ↓
  CANCELLED ← ← ← ← ← ← ← ← ← ← ← ←
```

### Business Rules
- One courier can handle only one active order at a time
- Express orders can only be assigned within distance threshold (0.5 units)
- Invalid state transitions are rejected with clear error messages
- Courier automatically freed upon order completion (DELIVERED/CANCELLED)
- Auto-progression based on courier proximity to pickup/drop locations

---

## 🛠 Technology Stack

- **Framework**: Django 4.2+ / Django REST Framework 3.14+
- **Database**: SQLite3 (in-memory or file-based)
- **Language**: Python 3.8+
- **API Style**: RESTful
- **Data Format**: JSON

---

## 📁 Project Structure

```
shyp_backend/
├── manage.py
├── requirements.txt
├── README.md
├── seed_data.py
│
├── shyp_backend/
│   ├── __init__.py
│   ├── settings.py
│   ├── urls.py
│   ├── wsgi.py
│   └── asgi.py
│
└── delivery/
    ├── __init__.py
    ├── models.py          # Order & Courier models with business logic
    ├── serializers.py     # DRF serializers for validation
    ├── views.py           # API endpoints and business logic
    ├── urls.py            # URL routing
    ├── admin.py           # Django admin configuration
    ├── apps.py
    ├── tests.py           # Unit tests
    └── migrations/        # Database migrations
```

---

## 🚀 Installation Guide

### Prerequisites
- Python 3.8 or higher
- pip (Python package manager)
- Virtual environment (recommended)

### Step-by-Step Setup

#### 1. Clone/Create Project Directory
```bash
mkdir shyp_backend
cd shyp_backend
```

#### 2. Create Virtual Environment
```bash
# Create virtual environment
python -m venv venv

# Activate virtual environment
# On macOS/Linux:
source venv/bin/activate
# On Windows:
venv\Scripts\activate
```

#### 3. Install Dependencies
```bash
pip install django djangorestframework
```

Or create `requirements.txt`:
```
Django==4.2.0
djangorestframework==3.14.0
```
Then run:
```bash
pip install -r requirements.txt
```

#### 4. Create Django Project
```bash
django-admin startproject shyp_backend .
python manage.py startapp delivery
```

#### 5. Configure Settings

Update `shyp_backend/settings.py`:

```python
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'rest_framework',
    'delivery',
]

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': 'db.sqlite3',
    }
}

REST_FRAMEWORK = {
    'DEFAULT_RENDERER_CLASSES': [
        'rest_framework.renderers.JSONRenderer',
    ],
    'DEFAULT_PARSER_CLASSES': [
        'rest_framework.parsers.JSONParser',
    ],
}
```

#### 6. Update Main URLs

Update `shyp_backend/urls.py`:
```python
from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('delivery.urls')),
]
```

#### 7. Copy Application Files
Copy the following files from the artifacts:
- `delivery/models.py`
- `delivery/serializers.py`
- `delivery/views.py`
- `delivery/urls.py`
- `delivery/tests.py`
- `seed_data.py` (root directory)

#### 8. Run Migrations
```bash
python manage.py makemigrations
python manage.py migrate
```

#### 9. Create Seed Data (Optional but Recommended)
```bash
python manage.py shell < seed_data.py
```

This creates 5 sample couriers at different locations in Mumbai.

#### 10. Create Superuser (Optional)
```bash
python manage.py createsuperuser
```

#### 11. Run Development Server
```bash
python manage.py runserver
```

Server will be available at: **http://127.0.0.1:8000**

---

## 📚 API Documentation

### Base URL
```
http://127.0.0.1:8000/api/
```

### Authentication
No authentication required for this assignment (can be added later)

---

## 🔵 Courier Endpoints

### 1. Get All Couriers
```http
GET /api/couriers/
```

**Response:**
```json
[
  {
    "id": 1,
    "name": "John Doe",
    "latitude": "19.076000",
    "longitude": "72.877700",
    "is_available": true,
    "created_at": "2026-01-10T09:00:00Z"
  }
]
```

### 2. Get Single Courier
```http
GET /api/couriers/{id}/
```

### 3. Create Courier
```http
POST /api/couriers/
Content-Type: application/json

{
  "name": "Alex Kumar",
  "latitude": "19.0720",
  "longitude": "72.8750"
}
```

### 4. Update Courier
```http
PUT /api/couriers/{id}/
Content-Type: application/json

{
  "name": "Alex Kumar",
  "latitude": "19.0730",
  "longitude": "72.8760",
  "is_available": true
}
```

### 5. Move Courier (Simulate Movement)
```http
POST /api/couriers/move/
Content-Type: application/json

{
  "courier_id": 1,
  "new_latitude": "19.0780",
  "new_longitude": "72.8780"
}
```

**Response:**
```json
{
  "message": "Courier location updated",
  "courier": {
    "id": 1,
    "name": "John Doe",
    "latitude": "19.078000",
    "longitude": "72.878000",
    "is_available": false
  }
}
```

### 6. Get Courier's Active Order
```http
GET /api/couriers/{id}/active_order/
```

**Response (with active order):**
```json
{
  "order": {
    "id": 5,
    "state": "IN_TRANSIT",
    "pickup_latitude": "19.076000",
    ...
  }
}
```

**Response (no active order):**
```json
{
  "message": "No active order"
}
```

---

## 🟢 Order Endpoints

### 1. Create Order (with Auto-Assignment)
```http
POST /api/orders/
Content-Type: application/json

{
  "pickup_latitude": "19.0760",
  "pickup_longitude": "72.8777",
  "drop_latitude": "19.0800",
  "drop_longitude": "72.8800",
  "delivery_type": "NORMAL",
  "package_details": "Electronics - Handle with care",
  "vehicle_details": ""
}
```

**Delivery Types:** `NORMAL` or `EXPRESS`

**Success Response:**
```json
{
  "order": {
    "id": 1,
    "pickup_latitude": "19.076000",
    "pickup_longitude": "72.877700",
    "drop_latitude": "19.080000",
    "drop_longitude": "72.880000",
    "delivery_type": "NORMAL",
    "package_details": "Electronics - Handle with care",
    "vehicle_details": "",
    "state": "ASSIGNED",
    "courier": 1,
    "courier_name": "John Doe",
    "assignment_reason": "Assigned to John Doe at distance 0.01",
    "created_at": "2026-01-11T10:30:00Z",
    "updated_at": "2026-01-11T10:30:00Z"
  },
  "assigned": true,
  "message": "Order created and assigned successfully"
}
```

**No Courier Available:**
```json
{
  "order": {
    "id": 2,
    "state": "CREATED",
    "courier": null,
    "assignment_reason": "No available couriers"
  },
  "assigned": false,
  "message": "No available couriers"
}
```

**Express Order Beyond Threshold:**
```json
{
  "assigned": false,
  "message": "No courier within express threshold (0.5). Nearest: 2.45"
}
```

### 2. Get All Orders
```http
GET /api/orders/
```

### 3. Get Single Order
```http
GET /api/orders/{id}/
```

### 4. Update Order
```http
PUT /api/orders/{id}/
Content-Type: application/json

{
  "pickup_latitude": "19.0760",
  "pickup_longitude": "72.8777",
  "drop_latitude": "19.0850",
  "drop_longitude": "72.8850",
  "delivery_type": "NORMAL",
  "package_details": "Updated details"
}
```

### 5. Delete Order
```http
DELETE /api/orders/{id}/
```

---

## 🔄 Order State Transition Endpoints

### Transition Order State
```http
POST /api/orders/{id}/transition/
Content-Type: application/json

{
  "new_state": "PICKED_UP"
}
```

**Valid State Transitions:**
- `CREATED` → `ASSIGNED`, `CANCELLED`
- `ASSIGNED` → `PICKED_UP`, `CANCELLED`
- `PICKED_UP` → `IN_TRANSIT`, `CANCELLED`
- `IN_TRANSIT` → `DELIVERED`, `CANCELLED`
- `DELIVERED` → (No transitions)
- `CANCELLED` → (No transitions)

**Success Response:**
```json
{
  "message": "Order transitioned to PICKED_UP",
  "order": {
    "id": 1,
    "state": "PICKED_UP",
    ...
  }
}
```

**Error Response (Invalid Transition):**
```json
{
  "error": "Invalid state transition from CREATED to DELIVERED"
}
```

---

## ⚡ Order Auto-Progression Endpoint

### Auto-Progress Based on Location
```http
POST /api/orders/{id}/progress/
```

**Behavior:**
- If courier near pickup (< 0.01 units) and state is `ASSIGNED` → `PICKED_UP`
- If state is `PICKED_UP` → `IN_TRANSIT`
- If courier near drop (< 0.01 units) and state is `IN_TRANSIT` → `DELIVERED`

**Response:**
```json
{
  "message": "Courier reached pickup location. Order marked as PICKED_UP",
  "order": {
    "id": 1,
    "state": "PICKED_UP",
    ...
  }
}
```

---

## 🧪 Testing Guide

### Run Unit Tests
```bash
# Run all tests
python manage.py test delivery

# Run specific test
python manage.py test delivery.tests.OrderTestCase.test_create_order_with_auto_assignment

# Run with verbose output
python manage.py test delivery -v 2
```

### Test Coverage
The test suite covers:
- ✅ Order creation with auto-assignment
- ✅ Express order threshold validation
- ✅ Invalid state transitions
- ✅ Valid state transitions
- ✅ Concurrent assignment prevention
- ✅ Courier availability management

### Manual Testing with Postman

Import the Postman collection (see artifacts) and test:

#### Complete Order Lifecycle Test

**Step 1: Create Order**
```bash
curl -X POST http://127.0.0.1:8000/api/orders/ \
  -H "Content-Type: application/json" \
  -d '{
    "pickup_latitude": "19.0760",
    "pickup_longitude": "72.8777",
    "drop_latitude": "19.0800",
    "drop_longitude": "72.8800",
    "delivery_type": "EXPRESS",
    "package_details": "Laptop"
  }'
```

**Step 2: Move Courier to Pickup**
```bash
curl -X POST http://127.0.0.1:8000/api/couriers/move/ \
  -H "Content-Type: application/json" \
  -d '{
    "courier_id": 1,
    "new_latitude": "19.0760",
    "new_longitude": "72.8777"
  }'
```

**Step 3: Progress Order**
```bash
curl -X POST http://127.0.0.1:8000/api/orders/1/progress/
```

**Step 4: Move Courier to Drop**
```bash
curl -X POST http://127.0.0.1:8000/api/couriers/move/ \
  -H "Content-Type: application/json" \
  -d '{
    "courier_id": 1,
    "new_latitude": "19.0800",
    "new_longitude": "72.8800"
  }'
```

**Step 5: Complete Delivery**
```bash
curl -X POST http://127.0.0.1:8000/api/orders/1/progress/
```

**Step 6: Verify Courier Available**
```bash
curl http://127.0.0.1:8000/api/couriers/1/
```

### Concurrency Testing

Run multiple order creation requests simultaneously to test race condition prevention:

```python
# test_concurrency.py
import requests
import threading

def create_order():
    response = requests.post('http://127.0.0.1:8000/api/orders/', json={
        "pickup_latitude": "19.0760",
        "pickup_longitude": "72.8777",
        "drop_latitude": "19.0800",
        "drop_longitude": "72.8800",
        "delivery_type": "NORMAL",
        "package_details": "Test"
    })
    print(f"Order created: {response.json()}")

# Create 10 orders simultaneously
threads = [threading.Thread(target=create_order) for _ in range(10)]
for t in threads:
    t.start()
for t in threads:
    t.join()
```

---

## 🏗 Design Decisions

### 1. State Machine Pattern
- **Why**: Ensures order lifecycle integrity and prevents invalid state transitions
- **Implementation**: Dictionary-based state graph with validation in `transition_to()` method
- **Benefit**: Clear business rules enforcement, easier debugging

### 2. Database-Level Locking
- **Why**: Prevent race conditions in concurrent order assignments
- **Implementation**: `select_for_update()` in atomic transactions
- **Benefit**: Thread-safe courier assignment without complex distributed locks

### 3. Manhattan Distance
- **Why**: Deterministic and computationally efficient
- **Implementation**: `abs(x1 - x2) + abs(y1 - y2)`
- **Benefit**: Consistent courier selection, avoids floating-point inconsistencies

### 4. Auto-Assignment on Creation
- **Why**: Simplifies user experience and ensures immediate courier allocation
- **Implementation**: Integrated into order creation API
- **Benefit**: Single API call for complete order initialization

### 5. Location-Based Progression
- **Why**: Automates state updates based on real-world conditions
- **Implementation**: Proximity threshold (0.01 units) triggers state changes
- **Benefit**: Reduces manual intervention, more realistic simulation

### 6. In-Memory/File Database
- **Why**: Assignment requirement for simplicity
- **Implementation**: SQLite with optional in-memory mode
- **Benefit**: Zero external dependencies, easy setup

---

## 🚀 Future Improvements

### Production-Ready Enhancements

1. **Distributed System Architecture**
   - Redis for distributed locking
   - Message queue (RabbitMQ/Kafka) for async processing
   - Celery workers for background tasks

2. **Real-Time Features**
   - WebSocket integration for live courier tracking
   - Push notifications for order status updates
   - Real-time availability dashboard

3. **Advanced Algorithms**
   - Machine learning for demand prediction
   - Dynamic pricing based on distance/demand
   - Multi-objective optimization (distance + traffic + courier rating)

4. **Scalability**
   - Database sharding by geographic region
   - Read replicas for query performance
   - Caching layer (Redis) for courier locations

5. **Observability**
   - Prometheus metrics
   - ELK stack for logging
   - Distributed tracing (Jaeger)

6. **Security**
   - JWT authentication
   - Role-based access control
   - Rate limiting
   - API key management

7. **Business Features**
   - Multi-stop deliveries
   - Courier ratings and reviews
   - Dynamic route optimization
   - Surge pricing
   - Scheduled deliveries

---

## 📊 Database Schema

### Courier Model
```
+----------------+------------------+
| Field          | Type             |
+----------------+------------------+
| id             | BigAutoField     |
| name           | CharField(100)   |
| latitude       | Decimal(9,6)     |
| longitude      | Decimal(9,6)     |
| is_available   | Boolean          |
| created_at     | DateTime         |
+----------------+------------------+
```

### Order Model
```
+-------------------+------------------+
| Field             | Type             |
+-------------------+------------------+
| id                | BigAutoField     |
| pickup_latitude   | Decimal(9,6)     |
| pickup_longitude  | Decimal(9,6)     |
| drop_latitude     | Decimal(9,6)     |
| drop_longitude    | Decimal(9,6)     |
| delivery_type     | CharField(10)    |
| package_details   | TextField        |
| vehicle_details   | TextField        |
| state             | CharField(20)    |
| courier           | ForeignKey       |
| assignment_reason | TextField        |
| created_at        | DateTime         |
| updated_at        | DateTime         |
+-------------------+------------------+
```

---

## 🐛 Troubleshooting

### Common Issues

**1. Module Not Found: rest_framework**
```bash
pip install djangorestframework
```

**2. Migration Errors**
```bash
# Delete migrations and database
rm -rf delivery/migrations/
rm db.sqlite3

# Recreate
python manage.py makemigrations delivery
python manage.py migrate
```

**3. Port Already in Use**
```bash
# Use different port
python manage.py runserver 8001
```

**4. CSRF Token Missing**
```bash
# Add to settings.py
CSRF_TRUSTED_ORIGINS = ['http://127.0.0.1:8000']
```

**5. Courier Not Available After Order Completion**
```bash
# Manually free courier
curl -X PUT http://127.0.0.1:8000/api/couriers/1/ \
  -H "Content-Type: application/json" \
  -d '{"is_available": true}'
```

---

## 📝 Assignment Checklist

- ✅ Order Management APIs
- ✅ Courier Management APIs
- ✅ State Machine Lifecycle
- ✅ Auto-Assignment Logic
- ✅ Concurrency Safety
- ✅ Courier Movement Simulation
- ✅ Order Progression
- ✅ Error Handling
- ✅ API Documentation
- ✅ Unit Tests
- ✅ Design Explanation

---

## 👨‍💻 Author

Created for **Let's Shyp Backend Engineering Intern Assignment**

---

## 📄 License

This is a technical assessment project. Not for commercial use.

---

## 🙏 Acknowledgments

- Django Documentation
- Django REST Framework Documentation
- Let's Shyp Team for the assignment
