from django.urls import path,include
from django.http import HttpResponse
urlpatterns=[path('health/',lambda request:HttpResponse('ok')),path('',include('orders.urls'))]
