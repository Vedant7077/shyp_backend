# urls.py
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import OrderViewSet, CourierViewSet

router = DefaultRouter()
router.register(r'orders', OrderViewSet, basename='order')
router.register(r'couriers', CourierViewSet, basename='courier')

urlpatterns = [
    path('api/', include(router.urls)),
]