# Backend API Specification for Guest Portal

This document describes all the API endpoints needed by the frontend guest portal, including request/response formats and data structures.

## Table of Contents
1. [Authentication](#authentication)
2. [Guest Profile](#guest-profile)
3. [Rooms & Booking](#rooms--booking)
4. [Memberships & Packages](#memberships--packages)
5. [Facilities & Check-in](#facilities--check-in)
6. [Billing](#billing)
7. [Common Response Format](#common-response-format)

---

## Authentication

### 1. Guest Registration
**Endpoint:** `POST /api/guest/register/`

**Request Body:**
```json
{
  "email": "john.doe@example.com",
  "password": "SecurePass123!",
  "password_confirm": "SecurePass123!",
  "first_name": "John",
  "last_name": "Doe",
  "phone_number": "+1234567890"
}
```

**Response (201 Created):**
```json
{
  "success": true,
  "message": "Registration successful",
  "data": {
    "guest": {
      "id": "uuid",
      "email": "john.doe@example.com",
      "first_name": "John",
      "last_name": "Doe",
      "phone_number": "+1234567890",
      "email_verified": false,
      "created_at": "2024-02-25T10:00:00Z"
    },
    "tokens": {
      "access": "jwt_access_token",
      "refresh": "jwt_refresh_token"
    }
  }
}
```

### 2. Guest Login
**Endpoint:** `POST /api/guest/login/`

**Request Body:**
```json
{
  "email": "john.doe@example.com",
  "password": "SecurePass123!"
}
```

**Response (200 OK):**
```json
{
  "success": true,
  "message": "Login successful",
  "data": {
    "guest": {
      "id": "uuid",
      "email": "john.doe@example.com",
      "first_name": "John",
      "last_name": "Doe",
      "phone_number": "+1234567890",
      "email_verified": true,
      "created_at": "2024-02-25T10:00:00Z"
    },
    "tokens": {
      "access": "jwt_access_token",
      "refresh": "jwt_refresh_token"
    }
  }
}
```

---

## Guest Profile

### 3. Get Guest Profile
**Endpoint:** `GET /api/guest/profile/`

**Headers:**
```
Authorization: Bearer {access_token}
```

**Response (200 OK):**
```json
{
  "success": true,
  "message": "Profile retrieved successfully",
  "data": {
    "id": "uuid",
    "email": "john.doe@example.com",
    "first_name": "John",
    "last_name": "Doe",
    "phone_number": "+1234567890",
    "date_of_birth": "1990-05-15",
    "nationality": "United States",
    "address": "123 Main St, New York, NY 10001",
    "email_verified": true,
    "created_at": "2024-01-10T10:00:00Z"
  }
}
```

### 4. Update Guest Profile
**Endpoint:** `PUT /api/guest/profile/update/` or `PATCH /api/guest/profile/update/`

**Headers:**
```
Authorization: Bearer {access_token}
```

**Request Body (all fields optional for PATCH):**
```json
{
  "first_name": "John",
  "last_name": "Doe",
  "phone_number": "+1234567890",
  "date_of_birth": "1990-05-15",
  "nationality": "United States",
  "address": "123 Main St, New York, NY 10001"
}
```

**Response (200 OK):**
```json
{
  "success": true,
  "message": "Profile updated successfully",
  "data": {
    "id": "uuid",
    "email": "john.doe@example.com",
    "first_name": "John",
    "last_name": "Doe",
    "phone_number": "+1234567890",
    "date_of_birth": "1990-05-15",
    "nationality": "United States",
    "address": "123 Main St, New York, NY 10001",
    "email_verified": true,
    "created_at": "2024-01-10T10:00:00Z"
  }
}
```

### 5. Change Password
**Endpoint:** `POST /api/guest/change-password/`

**Headers:**
```
Authorization: Bearer {access_token}
```

**Request Body:**
```json
{
  "old_password": "OldPass123!",
  "new_password": "NewPass123!",
  "new_password_confirm": "NewPass123!"
}
```

**Response (200 OK):**
```json
{
  "success": true,
  "message": "Password changed successfully"
}
```

---

## Rooms & Booking

### 6. Get Available Rooms (Public)
**Endpoint:** `GET /api/rooms/available/`

**Query Parameters:**
- `room_type` (optional): STANDARD, DELUXE, SUITE, PRESIDENTIAL
- `min_price` (optional): number
- `max_price` (optional): number
- `capacity` (optional): number
- `check_in_date` (optional): YYYY-MM-DD
- `check_out_date` (optional): YYYY-MM-DD

**Response (200 OK):**
```json
{
  "success": true,
  "message": "Rooms retrieved successfully",
  "data": [
    {
      "id": "uuid",
      "room_number": "101",
      "room_type": "STANDARD",
      "floor": 1,
      "capacity": 2,
      "price_per_night": 150.00,
      "amenities": ["WiFi", "TV", "Air Conditioning", "Mini Bar"],
      "description": "Comfortable standard room with city view",
      "images": ["/media/rooms/room-101.jpg"],
      "available": true
    }
  ]
}
```

### 7. Get Room Details
**Endpoint:** `GET /api/rooms/{room_id}/`

**Response (200 OK):**
```json
{
  "success": true,
  "message": "Room details retrieved successfully",
  "data": {
    "id": "uuid",
    "room_number": "101",
    "room_type": "STANDARD",
    "floor": 1,
    "capacity": 2,
    "price_per_night": 150.00,
    "amenities": ["WiFi", "TV", "Air Conditioning", "Mini Bar"],
    "description": "Comfortable standard room with city view",
    "images": ["/media/rooms/room-101.jpg"],
    "available": true
  }
}
```

### 8. Create Booking
**Endpoint:** `POST /api/guest/bookings/`

**Headers:**
```
Authorization: Bearer {access_token}
```

**Request Body:**
```json
{
  "room_id": "uuid",
  "check_in_date": "2024-03-15",
  "check_out_date": "2024-03-18",
  "number_of_guests": 2,
  "special_requests": "Late check-in requested"
}
```

**Response (201 Created):**
```json
{
  "success": true,
  "message": "Booking created successfully",
  "data": {
    "id": "uuid",
    "room_id": "uuid",
    "room_number": "301",
    "room_type": "SUITE",
    "guest_name": "John Doe",
    "guest_email": "john.doe@example.com",
    "check_in_date": "2024-03-15",
    "check_out_date": "2024-03-18",
    "number_of_guests": 2,
    "total_amount": 1350.00,
    "status": "CONFIRMED",
    "special_requests": "Late check-in requested",
    "nights": 3,
    "created_at": "2024-02-20T10:00:00Z"
  }
}
```

### 9. Get Guest Bookings
**Endpoint:** `GET /api/guest/bookings/`

**Headers:**
```
Authorization: Bearer {access_token}
```

**Query Parameters:**
- `status` (optional): PENDING, CONFIRMED, CHECKED_IN, COMPLETED, CANCELLED

**Response (200 OK):**
```json
{
  "success": true,
  "message": "Bookings retrieved successfully",
  "data": [
    {
      "id": "uuid",
      "room_id": "uuid",
      "room_number": "301",
      "room_type": "SUITE",
      "guest_name": "John Doe",
      "guest_email": "john.doe@example.com",
      "check_in_date": "2024-03-15",
      "check_out_date": "2024-03-18",
      "number_of_guests": 2,
      "total_amount": 1350.00,
      "status": "CONFIRMED",
      "special_requests": "Late check-in requested",
      "nights": 3,
      "created_at": "2024-02-20T10:00:00Z"
    }
  ]
}
```

### 10. Get Booking Details
**Endpoint:** `GET /api/guest/bookings/{booking_id}/`

**Headers:**
```
Authorization: Bearer {access_token}
```

**Response (200 OK):**
```json
{
  "success": true,
  "message": "Booking details retrieved successfully",
  "data": {
    "id": "uuid",
    "room_id": "uuid",
    "room_number": "301",
    "room_type": "SUITE",
    "guest_name": "John Doe",
    "guest_email": "john.doe@example.com",
    "check_in_date": "2024-03-15",
    "check_out_date": "2024-03-18",
    "number_of_guests": 2,
    "total_amount": 1350.00,
    "status": "CONFIRMED",
    "special_requests": "Late check-in requested",
    "nights": 3,
    "created_at": "2024-02-20T10:00:00Z",
    "updated_at": "2024-02-20T10:00:00Z"
  }
}
```

### 11. Cancel Booking
**Endpoint:** `POST /api/guest/bookings/{booking_id}/cancel/`

**Headers:**
```
Authorization: Bearer {access_token}
```

**Response (200 OK):**
```json
{
  "success": true,
  "message": "Booking cancelled successfully",
  "data": {
    "id": "uuid",
    "status": "CANCELLED",
    "updated_at": "2024-02-25T10:00:00Z"
  }
}
```

---

## Memberships & Packages

### 12. Get Available Packages (Public)
**Endpoint:** `GET /api/packages/`

**Query Parameters:**
- `category` (optional): FITNESS, WELLNESS, PREMIUM

**Response (200 OK):**
```json
{
  "success": true,
  "message": "Packages retrieved successfully",
  "data": [
    {
      "id": "uuid",
      "name": "Premium Fitness Package",
      "category": "FITNESS",
      "price": 249.99,
      "duration_days": 90,
      "max_visits": null,
      "description": "Unlimited access to gym and pool for 3 months",
      "included_facilities": [
        {
          "id": "uuid",
          "name": "Gym"
        },
        {
          "id": "uuid",
          "name": "Swimming Pool"
        }
      ],
      "status": "APPROVED"
    }
  ]
}
```

### 13. Purchase Package
**Endpoint:** `POST /api/guest/packages/{package_id}/purchase/`

**Headers:**
```
Authorization: Bearer {access_token}
```

**Request Body:**
```json
{
  "payment_method": "CREDIT_CARD",
  "transaction_id": "TXN123456"
}
```

**Response (201 Created):**
```json
{
  "success": true,
  "message": "Package purchased successfully",
  "data": {
    "membership_id": "uuid",
    "member_id": "uuid",
    "member_unique_id": "3920",
    "package_id": "uuid",
    "package_name": "Premium Fitness Package",
    "membership_start": "2024-02-25",
    "membership_end": "2024-05-25",
    "visits_remaining": null,
    "payment_id": "uuid"
  }
}
```

### 14. Get Guest Memberships
**Endpoint:** `GET /api/guest/memberships/`

**Headers:**
```
Authorization: Bearer {access_token}
```

**Query Parameters:**
- `active_only` (optional): true/false

**Response (200 OK):**
```json
{
  "success": true,
  "message": "Memberships retrieved successfully",
  "data": [
    {
      "id": "uuid",
      "member_id": "uuid",
      "member_unique_id": "3920",
      "package_name": "Premium Fitness Package",
      "package_category": "FITNESS",
      "membership_start": "2024-02-01",
      "membership_end": "2024-05-01",
      "visits_remaining": 25,
      "is_active": true,
      "included_facilities": [
        {
          "id": "uuid",
          "name": "Gym",
          "description": "State-of-the-art fitness center",
          "opening_time": "06:00",
          "closing_time": "22:00",
          "max_capacity": 50,
          "current_occupancy": 23
        }
      ]
    }
  ]
}
```

---

## Facilities & Check-in

### 15. Get All Facilities (Public)
**Endpoint:** `GET /api/facilities/`

**Response (200 OK):**
```json
{
  "success": true,
  "message": "Facilities retrieved successfully",
  "data": [
    {
      "id": "uuid",
      "name": "Gym",
      "description": "State-of-the-art fitness center with modern equipment",
      "opening_time": "06:00",
      "closing_time": "22:00",
      "max_capacity": 50,
      "current_occupancy": 23,
      "status": "APPROVED"
    }
  ]
}
```

### 16. Get Facility Details
**Endpoint:** `GET /api/facilities/{facility_id}/`

**Response (200 OK):**
```json
{
  "success": true,
  "message": "Facility details retrieved successfully",
  "data": {
    "id": "uuid",
    "name": "Gym",
    "description": "State-of-the-art fitness center with modern equipment",
    "opening_time": "06:00",
    "closing_time": "22:00",
    "max_capacity": 50,
    "current_occupancy": 23,
    "status": "APPROVED"
  }
}
```

### 17. Check-in to Facility
**Endpoint:** `POST /api/guest/check-in/`

**Headers:**
```
Authorization: Bearer {access_token}
```

**Request Body:**
```json
{
  "facility_id": "uuid",
  "membership_id": "uuid"
}
```

**Response (201 Created):**
```json
{
  "success": true,
  "message": "Checked in successfully",
  "data": {
    "id": "uuid",
    "facility_id": "uuid",
    "facility_name": "Gym",
    "membership_id": "uuid",
    "entry_time": "2024-02-25T08:30:00Z",
    "exit_time": null,
    "status": "CHECKED_IN"
  }
}
```

**Business Logic:**
- Verify membership is active
- Verify facility is included in membership
- Check if facility is at max capacity
- Deduct visit count if limited package
- Update facility occupancy

### 18. Check-out from Facility
**Endpoint:** `POST /api/guest/check-out/{checkin_id}/`

**Headers:**
```
Authorization: Bearer {access_token}
```

**Response (200 OK):**
```json
{
  "success": true,
  "message": "Checked out successfully",
  "data": {
    "id": "uuid",
    "facility_id": "uuid",
    "facility_name": "Gym",
    "entry_time": "2024-02-25T08:30:00Z",
    "exit_time": "2024-02-25T10:15:00Z",
    "duration_minutes": 105,
    "status": "CHECKED_OUT"
  }
}
```

### 19. Get Check-in History
**Endpoint:** `GET /api/guest/check-in/history/`

**Headers:**
```
Authorization: Bearer {access_token}
```

**Query Parameters:**
- `facility_id` (optional): uuid
- `start_date` (optional): YYYY-MM-DD
- `end_date` (optional): YYYY-MM-DD

**Response (200 OK):**
```json
{
  "success": true,
  "message": "Check-in history retrieved successfully",
  "data": [
    {
      "id": "uuid",
      "facility_id": "uuid",
      "facility_name": "Gym",
      "entry_time": "2024-02-23T08:30:00Z",
      "exit_time": "2024-02-23T10:15:00Z",
      "duration_minutes": 105,
      "status": "CHECKED_OUT"
    }
  ]
}
```

---

## Billing

### 20. Get Guest Folios
**Endpoint:** `GET /api/guest/folios/`

**Headers:**
```
Authorization: Bearer {access_token}
```

**Query Parameters:**
- `booking_id` (optional): uuid
- `payment_status` (optional): PAID, UNPAID, PARTIAL

**Response (200 OK):**
```json
{
  "success": true,
  "message": "Folios retrieved successfully",
  "data": [
    {
      "id": "uuid",
      "booking_id": "uuid",
      "guest_name": "John Doe",
      "room_number": "301",
      "check_in_date": "2024-03-15",
      "check_out_date": "2024-03-18",
      "subtotal": 1350.00,
      "tax": 162.00,
      "service_charge": 135.00,
      "total": 1647.00,
      "payment_status": "UNPAID",
      "charges": [
        {
          "id": "uuid",
          "category": "ROOM_REVENUE",
          "description": "Room 301 - 3 night(s)",
          "amount": 1350.00,
          "date": "2024-03-15"
        }
      ],
      "payments": [],
      "created_at": "2024-03-15T10:00:00Z"
    }
  ]
}
```

### 21. Get Folio Details
**Endpoint:** `GET /api/guest/folios/{folio_id}/`

**Headers:**
```
Authorization: Bearer {access_token}
```

**Response (200 OK):**
```json
{
  "success": true,
  "message": "Folio details retrieved successfully",
  "data": {
    "id": "uuid",
    "booking_id": "uuid",
    "guest_name": "John Doe",
    "room_number": "301",
    "check_in_date": "2024-03-15",
    "check_out_date": "2024-03-18",
    "subtotal": 1350.00,
    "tax": 162.00,
    "service_charge": 135.00,
    "total": 1647.00,
    "payment_status": "UNPAID",
    "charges": [
      {
        "id": "uuid",
        "category": "ROOM_REVENUE",
        "description": "Room 301 - 3 night(s)",
        "amount": 1350.00,
        "date": "2024-03-15",
        "created_at": "2024-03-15T10:00:00Z"
      }
    ],
    "payments": [],
    "created_at": "2024-03-15T10:00:00Z",
    "updated_at": "2024-03-15T10:00:00Z"
  }
}
```

### 22. Process Payment
**Endpoint:** `POST /api/guest/payments/`

**Headers:**
```
Authorization: Bearer {access_token}
```

**Request Body:**
```json
{
  "folio_id": "uuid",
  "amount": 1647.00,
  "payment_method": "CREDIT_CARD",
  "transaction_id": "TXN123456",
  "remarks": "Full payment"
}
```

**Response (201 Created):**
```json
{
  "success": true,
  "message": "Payment processed successfully",
  "data": {
    "id": "uuid",
    "folio_id": "uuid",
    "amount": 1647.00,
    "payment_method": "CREDIT_CARD",
    "transaction_id": "TXN123456",
    "remarks": "Full payment",
    "payment_date": "2024-03-18T14:00:00Z",
    "folio_payment_status": "PAID"
  }
}
```

---

## Common Response Format

All API responses follow this standardized format:

### Success Response
```json
{
  "success": true,
  "message": "Operation successful",
  "data": { /* response data */ }
}
```

### Error Response
```json
{
  "success": false,
  "message": "Error message",
  "errors": {
    "field_name": ["Error detail 1", "Error detail 2"]
  }
}
```

### HTTP Status Codes
- `200 OK` - Successful GET, PUT, PATCH, DELETE
- `201 Created` - Successful POST (resource created)
- `400 Bad Request` - Validation errors
- `401 Unauthorized` - Authentication required or failed
- `403 Forbidden` - Insufficient permissions
- `404 Not Found` - Resource not found
- `500 Internal Server Error` - Server error

---

## Data Types & Enums

### Room Types
- `STANDARD`
- `DELUXE`
- `SUITE`
- `PRESIDENTIAL`

### Booking Status
- `PENDING`
- `CONFIRMED`
- `CHECKED_IN`
- `COMPLETED`
- `CANCELLED`

### Payment Status
- `PAID`
- `UNPAID`
- `PARTIAL`

### Payment Methods
- `CREDIT_CARD`
- `DEBIT_CARD`
- `CASH`
- `BANK_TRANSFER`

### Package Categories
- `FITNESS`
- `WELLNESS`
- `PREMIUM`
- `GENERAL`

### Charge Categories
- `ROOM_REVENUE`
- `FOOD_BEVERAGE`
- `MINIBAR`
- `LAUNDRY`
- `SPA`
- `OTHER`

### Check-in Status
- `CHECKED_IN`
- `CHECKED_OUT`

---

## Authentication

All authenticated endpoints require a JWT token in the Authorization header:

```
Authorization: Bearer {access_token}
```

### Token Refresh
**Endpoint:** `POST /api/guest/token/refresh/`

**Request Body:**
```json
{
  "refresh": "jwt_refresh_token"
}
```

**Response (200 OK):**
```json
{
  "access": "new_jwt_access_token"
}
```

---

## Notes for Backend Developer

1. **Guest vs Staff Authentication:**
   - Guests use separate authentication from staff
   - Guest tokens should include `type: 'guest'` in JWT payload
   - Separate permission classes for guest endpoints

2. **Member Creation:**
   - When a guest purchases a package, automatically create a Member record
   - Generate unique member ID (e.g., "3920")
   - Link guest account to member record

3. **Occupancy Tracking:**
   - Update facility occupancy on check-in/check-out
   - Implement real-time occupancy queries
   - Consider WebSocket for live updates (optional)

4. **Visit Tracking:**
   - Deduct visits on check-in for limited packages
   - Prevent check-in when visits = 0
   - Unlimited packages should have `visits_remaining = null`

5. **Booking Validation:**
   - Check room availability for date range
   - Prevent double booking
   - Calculate total amount automatically
   - Create folio automatically on booking

6. **Payment Processing:**
   - Update folio payment status after payment
   - Support partial payments
   - Track payment history

7. **Data Relationships:**
   - Guest → Bookings → Folio → Charges/Payments
   - Guest → Member → Memberships → Packages → Facilities
   - Memberships → Attendance (check-ins)

8. **Permissions:**
   - Guests can only access their own data
   - Implement proper authorization checks
   - Validate membership access to facilities

9. **Trailing Slashes:**
   - All endpoints should end with `/`
   - Django's `APPEND_SLASH=True` is enabled

10. **CORS:**
    - Enable CORS for frontend domain
    - Allow credentials for JWT cookies (if used)

---

## Testing Checklist

- [ ] Guest registration and login
- [ ] JWT token generation and validation
- [ ] Profile CRUD operations
- [ ] Room browsing (public)
- [ ] Booking creation and management
- [ ] Package browsing (public)
- [ ] Package purchase and membership creation
- [ ] Facility check-in/check-out
- [ ] Visit tracking and deduction
- [ ] Occupancy management
- [ ] Folio and payment processing
- [ ] Authorization checks (guests can only access own data)
- [ ] Error handling and validation
- [ ] Response format consistency

---

## Contact

For questions or clarifications about the API specification, please contact the frontend team.
