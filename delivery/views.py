# views.py
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.core.exceptions import ValidationError
from django.db import transaction
from .models import Order, Courier
from .serializers import (
    OrderSerializer, OrderCreateSerializer, CourierSerializer,
    OrderStateTransitionSerializer, CourierMovementSerializer
)

class OrderViewSet(viewsets.ModelViewSet):
    queryset = Order.objects.all()
    
    def get_serializer_class(self):
        if self.action == 'create':
            return OrderCreateSerializer
        return OrderSerializer
    
    def create(self, request, *args, **kwargs):
        """Create order and auto-assign courier"""
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        with transaction.atomic():
            order = serializer.save()
            
            # Auto-assign courier
            assigned = Order.auto_assign_courier(order)
            
            order.refresh_from_db()
            response_serializer = OrderSerializer(order)
            
            return Response({
                'order': response_serializer.data,
                'assigned': assigned,
                'message': order.assignment_reason if not assigned else 'Order created and assigned successfully'
            }, status=status.HTTP_201_CREATED)
    
    @action(detail=True, methods=['post'])
    def transition(self, request, pk=None):
        """Transition order to new state"""
        order = self.get_object()
        serializer = OrderStateTransitionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        new_state = serializer.validated_data['new_state']
        
        try:
            order.transition_to(new_state)
            
            # If transitioning to DELIVERED or CANCELLED, free up the courier
            if new_state in [Order.DELIVERED, Order.CANCELLED] and order.courier:
                order.courier.is_available = True
                order.courier.save()
            
            return Response({
                'message': f'Order transitioned to {new_state}',
                'order': OrderSerializer(order).data
            })
        except ValidationError as e:
            return Response({
                'error': str(e)
            }, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=True, methods=['post'])
    def progress(self, request, pk=None):
        """Auto-progress order based on courier location"""
        order = self.get_object()
        
        if not order.courier:
            return Response({
                'error': 'No courier assigned to this order'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        courier = order.courier
        
        try:
            # Calculate distances
            distance_to_pickup = courier.calculate_distance(
                order.pickup_latitude, order.pickup_longitude
            )
            distance_to_drop = courier.calculate_distance(
                order.drop_latitude, order.drop_longitude
            )
            
            threshold = 0.01  # Distance threshold for reaching location
            
            # Auto-progress based on location
            if order.state == Order.ASSIGNED and distance_to_pickup < threshold:
                order.transition_to(Order.PICKED_UP)
                message = 'Courier reached pickup location. Order marked as PICKED_UP'
            
            elif order.state == Order.PICKED_UP:
                order.transition_to(Order.IN_TRANSIT)
                message = 'Order in transit'
            
            elif order.state == Order.IN_TRANSIT and distance_to_drop < threshold:
                order.transition_to(Order.DELIVERED)
                courier.is_available = True
                courier.save()
                message = 'Courier reached drop location. Order DELIVERED'
            
            else:
                message = f'No state change. Distance to pickup: {distance_to_pickup:.4f}, to drop: {distance_to_drop:.4f}'
            
            return Response({
                'message': message,
                'order': OrderSerializer(order).data
            })
        
        except ValidationError as e:
            return Response({
                'error': str(e)
            }, status=status.HTTP_400_BAD_REQUEST)


class CourierViewSet(viewsets.ModelViewSet):
    queryset = Courier.objects.all()
    serializer_class = CourierSerializer
    
    @action(detail=False, methods=['post'])
    def move(self, request):
        """Simulate courier movement"""
        serializer = CourierMovementSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        try:
            courier = Courier.objects.get(id=serializer.validated_data['courier_id'])
            courier.latitude = serializer.validated_data['new_latitude']
            courier.longitude = serializer.validated_data['new_longitude']
            courier.save()
            
            return Response({
                'message': 'Courier location updated',
                'courier': CourierSerializer(courier).data
            })
        except Courier.DoesNotExist:
            return Response({
                'error': 'Courier not found'
            }, status=status.HTTP_404_NOT_FOUND)
    
    @action(detail=True, methods=['get'])
    def active_order(self, request, pk=None):
        """Get active order for courier"""
        courier = self.get_object()
        
        active_order = Order.objects.filter(
            courier=courier,
            state__in=[Order.ASSIGNED, Order.PICKED_UP, Order.IN_TRANSIT]
        ).first()
        
        if active_order:
            return Response({
                'order': OrderSerializer(active_order).data
            })
        else:
            return Response({
                'message': 'No active order'
            })