# tests.py
from django.test import TestCase
from rest_framework.test import APITestCase
from rest_framework import status
from .models import Order, Courier
from decimal import Decimal

class OrderTestCase(APITestCase):
    def setUp(self):
        # Create test couriers
        self.courier1 = Courier.objects.create(
            name="Test Courier 1",
            latitude=Decimal("19.0760"),
            longitude=Decimal("72.8777"),
            is_available=True
        )
        self.courier2 = Courier.objects.create(
            name="Test Courier 2",
            latitude=Decimal("19.0896"),
            longitude=Decimal("72.8656"),
            is_available=True
        )
    
    def test_create_order_with_auto_assignment(self):
        """Test order creation with automatic courier assignment"""
        data = {
            "pickup_latitude": "19.0760",
            "pickup_longitude": "72.8777",
            "drop_latitude": "19.0800",
            "drop_longitude": "72.8800",
            "delivery_type": "NORMAL",
            "package_details": "Test package"
        }
        response = self.client.post('/api/orders/', data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(response.data['assigned'])
        self.assertEqual(response.data['order']['state'], 'ASSIGNED')
    
    def test_express_order_beyond_threshold(self):
        """Test express order fails when no courier within threshold"""
        data = {
            "pickup_latitude": "20.0000",
            "pickup_longitude": "73.0000",
            "drop_latitude": "20.0100",
            "drop_longitude": "73.0100",
            "delivery_type": "EXPRESS",
            "package_details": "Express package"
        }
        response = self.client.post('/api/orders/', data, format='json')
        
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertFalse(response.data['assigned'])
        self.assertEqual(response.data['order']['state'], 'CREATED')
    
    def test_invalid_state_transition(self):
        """Test that invalid state transitions are rejected"""
        order = Order.objects.create(
            pickup_latitude=Decimal("19.0760"),
            pickup_longitude=Decimal("72.8777"),
            drop_latitude=Decimal("19.0800"),
            drop_longitude=Decimal("72.8800"),
            delivery_type="NORMAL",
            state="CREATED"
        )
        
        response = self.client.post(
            f'/api/orders/{order.id}/transition/',
            {"new_state": "DELIVERED"},
            format='json'
        )
        
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
    
    def test_valid_state_transition(self):
        """Test valid state transition"""
        order = Order.objects.create(
            pickup_latitude=Decimal("19.0760"),
            pickup_longitude=Decimal("72.8777"),
            drop_latitude=Decimal("19.0800"),
            drop_longitude=Decimal("72.8800"),
            delivery_type="NORMAL",
            state="CREATED",
            courier=self.courier1
        )
        order.state = "ASSIGNED"
        order.save()
        
        response = self.client.post(
            f'/api/orders/{order.id}/transition/',
            {"new_state": "PICKED_UP"},
            format='json'
        )
        
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        order.refresh_from_db()
        self.assertEqual(order.state, "PICKED_UP")
    
    def test_concurrent_assignment_prevention(self):
        """Test that same courier cannot be assigned to multiple orders"""
        data1 = {
            "pickup_latitude": "19.0760",
            "pickup_longitude": "72.8777",
            "drop_latitude": "19.0800",
            "drop_longitude": "72.8800",
            "delivery_type": "NORMAL"
        }
        
        # First order
        response1 = self.client.post('/api/orders/', data1, format='json')
        self.assertTrue(response1.data['assigned'])
        
        # Second order (should not get the same courier)
        response2 = self.client.post('/api/orders/', data1, format='json')
        
        order1 = Order.objects.get(id=response1.data['order']['id'])
        order2 = Order.objects.get(id=response2.data['order']['id'])
        
        # Ensure different couriers or one unassigned
        if order2.courier:
            self.assertNotEqual(order1.courier.id, order2.courier.id)