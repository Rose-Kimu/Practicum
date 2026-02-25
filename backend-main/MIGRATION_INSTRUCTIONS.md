# Database Migration Instructions

## Step 1: Create Migrations

Run the following commands to create and apply migrations for the new rooms app:

```bash
cd backend-main
python manage.py makemigrations rooms
python manage.py migrate
```

## Step 2: Create Superuser (if not exists)

```bash
python manage.py createsuperuser
```

## Step 3: Run the Server

```bash
python manage.py runserver
```

## Step 4: Test the New Endpoints

The following endpoints are now available:

### Rooms
- GET /api/rooms/ - List all rooms
- POST /api/rooms/ - Create a room
- GET /api/rooms/{id}/ - Get room details
- PATCH /api/rooms/{id}/ - Update room
- GET /api/rooms/stats/occupancy/ - Get occupancy statistics

### Bookings
- GET /api/bookings/ - List all bookings
- POST /api/bookings/ - Create a booking
- POST /api/bookings/create-with-folio/ - Create booking with folio
- PATCH /api/bookings/{id}/cancel/ - Cancel booking

### Folios
- GET /api/folios/ - List all folios
- GET /api/folios/{id}/ - Get folio details

### Charges
- POST /api/charges/ - Add charge to folio

### Payments
- POST /api/payments/ - Process payment

### Analytics
- GET /api/analytics/kpis/ - Get dashboard KPIs

## Step 5: Update Frontend

The frontend API clients need to be updated to remove mock data flags:

1. Update `frontend/api/rooms/rooms.api.ts` - Set `USE_MOCK_DATA = false`
2. Update `frontend/api/billing/billing.api.ts` - Set `USE_MOCK_DATA = false`
3. Update `frontend/api/analytics/analytics.api.ts` - Set `USE_MOCK_DATA = false`

## Notes

- All endpoints require authentication (JWT token)
- Rooms are scoped to the user's hotel
- Bookings automatically create folios with room charges
- Folios automatically calculate totals when charges are added
- Payment status is automatically updated when payments are processed
