from django.shortcuts import render
from rest_framework import generics, permissions
from .serializers import LedgerTransactionSerializer

class LedgerTransactionCreateView(generics.CreateAPIView):
    serializer_class = LedgerTransactionSerializer
    permission_classes = [permissions.IsAuthenticated]






