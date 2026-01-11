# serializers.py
from rest_framework import serializers
from .models import Order, Courier

class CourierSerializer(serializers.ModelSerializer):
    class Meta:
        model = Courier
        fields = ['id', 'name', 'latitude', 'longitude', 'is_available', 'created_at']
        read_only_fields = ['id', 'created_at']


class OrderCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Order
        fields = [
            'pickup_latitude', 'pickup_longitude',
            'drop_latitude', 'drop_longitude',
            'delivery_type', 'package_details', 'vehicle_details'
        ]
    
    def validate(self, data):
        if data['delivery_type'] not in [Order.EXPRESS, Order.NORMAL]:
            raise serializers.ValidationError("Invalid delivery type")
        return data


class OrderSerializer(serializers.ModelSerializer):
    courier_name = serializers.CharField(source='courier.name', read_only=True)
    
    class Meta:
        model = Order
        fields = [
            'id', 'pickup_latitude', 'pickup_longitude',
            'drop_latitude', 'drop_longitude',
            'delivery_type', 'package_details', 'vehicle_details',
            'state', 'courier', 'courier_name', 'assignment_reason',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'state', 'courier', 'assignment_reason', 'created_at', 'updated_at']


class OrderStateTransitionSerializer(serializers.Serializer):
    new_state = serializers.ChoiceField(choices=Order.STATE_CHOICES)


class CourierMovementSerializer(serializers.Serializer):
    courier_id = serializers.IntegerField()
    new_latitude = serializers.DecimalField(max_digits=9, decimal_places=6)
    new_longitude = serializers.DecimalField(max_digits=9, decimal_places=6)