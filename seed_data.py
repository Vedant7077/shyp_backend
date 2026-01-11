# seed_data.py
# Run this as: python manage.py shell < seed_data.py

from delivery.models import Courier

# Create sample couriers
couriers_data = [
    {"name": "John Doe", "latitude": 19.0760, "longitude": 72.8777},
    {"name": "Jane Smith", "latitude": 19.0896, "longitude": 72.8656},
    {"name": "Mike Johnson", "latitude": 19.0728, "longitude": 72.8826},
    {"name": "Sarah Williams", "latitude": 19.0800, "longitude": 72.8700},
    {"name": "Tom Brown", "latitude": 19.0650, "longitude": 72.8900},
]

for courier_data in couriers_data:
    Courier.objects.get_or_create(
        name=courier_data["name"],
        defaults={
            "latitude": courier_data["latitude"],
            "longitude": courier_data["longitude"],
            "is_available": True
        }
    )

print("✅ Seed data created successfully!")
print(f"Total couriers: {Courier.objects.count()}")