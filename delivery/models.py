# models.py
from django.db import models, transaction
from django.core.exceptions import ValidationError
from decimal import Decimal
import math

class Courier(models.Model):
    name = models.CharField(max_length=100)
    latitude = models.DecimalField(max_digits=9, decimal_places=6)
    longitude = models.DecimalField(max_digits=9, decimal_places=6)
    is_available = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'couriers'
    
    def __str__(self):
        return f"{self.name} - {'Available' if self.is_available else 'Busy'}"
    
    def calculate_distance(self, lat, lon):
        """Calculate Manhattan distance"""
        return abs(float(self.latitude) - float(lat)) + abs(float(self.longitude) - float(lon))


class Order(models.Model):
    # Order States
    CREATED = 'CREATED'
    ASSIGNED = 'ASSIGNED'
    PICKED_UP = 'PICKED_UP'
    IN_TRANSIT = 'IN_TRANSIT'
    DELIVERED = 'DELIVERED'
    CANCELLED = 'CANCELLED'
    
    STATE_CHOICES = [
        (CREATED, 'Created'),
        (ASSIGNED, 'Assigned'),
        (PICKED_UP, 'Picked Up'),
        (IN_TRANSIT, 'In Transit'),
        (DELIVERED, 'Delivered'),
        (CANCELLED, 'Cancelled'),
    ]
    
    # Valid state transitions
    STATE_TRANSITIONS = {
        CREATED: [ASSIGNED, CANCELLED],
        ASSIGNED: [PICKED_UP, CANCELLED],
        PICKED_UP: [IN_TRANSIT, CANCELLED],
        IN_TRANSIT: [DELIVERED, CANCELLED],
        DELIVERED: [],
        CANCELLED: [],
    }
    
    # Delivery Types
    EXPRESS = 'EXPRESS'
    NORMAL = 'NORMAL'
    
    DELIVERY_TYPE_CHOICES = [
        (EXPRESS, 'Express'),
        (NORMAL, 'Normal'),
    ]
    
    # Fields
    pickup_latitude = models.DecimalField(max_digits=9, decimal_places=6)
    pickup_longitude = models.DecimalField(max_digits=9, decimal_places=6)
    drop_latitude = models.DecimalField(max_digits=9, decimal_places=6)
    drop_longitude = models.DecimalField(max_digits=9, decimal_places=6)
    delivery_type = models.CharField(max_length=10, choices=DELIVERY_TYPE_CHOICES)
    package_details = models.TextField(blank=True, null=True)
    vehicle_details = models.TextField(blank=True, null=True)
    
    state = models.CharField(max_length=20, choices=STATE_CHOICES, default=CREATED)
    courier = models.ForeignKey(Courier, on_delete=models.SET_NULL, null=True, blank=True, related_name='orders')
    
    assignment_reason = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'orders'
    
    def __str__(self):
        return f"Order #{self.id} - {self.state}"
    
    def transition_to(self, new_state):
        """Validate and transition to new state"""
        if new_state not in self.STATE_TRANSITIONS.get(self.state, []):
            raise ValidationError(
                f"Invalid state transition from {self.state} to {new_state}"
            )
        self.state = new_state
        self.save()
    
    @classmethod
    def auto_assign_courier(cls, order, express_threshold=0.5):
        """
        Auto-assign nearest eligible courier to order
        express_threshold: Maximum distance for express orders
        """
        with transaction.atomic():
            # Lock available couriers to prevent race conditions
            available_couriers = Courier.objects.select_for_update().filter(
                is_available=True
            )
            
            if not available_couriers.exists():
                order.assignment_reason = "No available couriers"
                order.save()
                return False
            
            # Calculate distances and find nearest
            courier_distances = []
            for courier in available_couriers:
                distance = courier.calculate_distance(
                    order.pickup_latitude,
                    order.pickup_longitude
                )
                courier_distances.append((courier, distance))
            
            # Sort by distance
            courier_distances.sort(key=lambda x: x[1])
            nearest_courier, nearest_distance = courier_distances[0]
            
            # Check express delivery threshold
            if order.delivery_type == cls.EXPRESS and nearest_distance > express_threshold:
                order.assignment_reason = f"No courier within express threshold ({express_threshold}). Nearest: {nearest_distance:.2f}"
                order.save()
                return False
            
            # Assign courier
            order.courier = nearest_courier
            order.state = cls.ASSIGNED
            nearest_courier.is_available = False
            nearest_courier.save()
            order.assignment_reason = f"Assigned to {nearest_courier.name} at distance {nearest_distance:.2f}"
            order.save()
            
            return True