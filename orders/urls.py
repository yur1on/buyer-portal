from django.urls import path
from . import views
urlpatterns=[path('',views.detail,name='detail'),path('products/',views.products,name='products'),path('documents/',views.documents,name='documents'),path('buyer/',views.buyer,name='buyer'),path('invoice/',views.invoice,name='invoice'),path('invoice/view/',views.invoice_view,name='invoice_view')]
