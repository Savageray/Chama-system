from django.shortcuts import render
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status
from .serializers import MemberSerializer
from django.http import JsonResponse
from .models import Member
from mpesa.models import MpesaTransaction
from django.views.decorators.csrf import csrf_exempt
import json
from decimal import Decimal


# List all members or add a new member
@api_view(['GET', 'POST'])
def member_list(request):
    if request.method == 'GET':
        members = Member.objects.all()
        serializer = MemberSerializer(members, many=True)
        return Response(serializer.data)
    
    elif request.method == 'POST':
        serializer = MemberSerializer(data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

# Retrieve, update, or delete a single member
@api_view(['GET', 'PUT', 'DELETE'])
def member_detail(request, pk):
    try:
        member = Member.objects.get(pk=pk)
    except Member.DoesNotExist:
        return Response({'error': 'Member not found'}, status=status.HTTP_404_NOT_FOUND)
    
    if request.method == 'GET':
        serializer = MemberSerializer(member)
        return Response(serializer.data)
    
    elif request.method == 'PUT':
        serializer = MemberSerializer(member, data=request.data)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    elif request.method == 'DELETE':
        member.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

@csrf_exempt
def add_contribution(request):
    if request.method == "POST":
        try:
            data = json.loads(request.body)
            member_id = data.get("member_id")
            amount = data.get("amount")

            member = Member.objects.get(id=member_id)

            # Save contribution as MpesaTransaction (pending until paid)
            transaction = MpesaTransaction.objects.create(
                member=member,
                amount=amount,
                phone_number=member.phone,
                status="Pending"
            )

            return JsonResponse({
                "status": "success",
                "transaction_id": transaction.id,
                "member": member.name,
                "amount": amount
            })

        except Member.DoesNotExist:
            return JsonResponse({"status": "error", "message": "Member not found"}, status=404)
        except Exception as e:
            return JsonResponse({"status": "error", "message": str(e)}, status=400)

    return JsonResponse({"status": "error", "message": "POST request required"}, status=400)

def get_member_details(request, member_id):
    try:
        member = Member.objects.get(id=member_id)
        return JsonResponse({
            "id": member.id,
            "name": member.name,
            "phone": member.phone,
            "join_date": member.join_date,
            "total_contributions": float(member.total_contributions)
        })
    except Member.DoesNotExist:
        return JsonResponse({"status": "error", "message": "Member not found"}, status=404)


def get_member_contributions(request, member_id):
    try:
        member = Member.objects.get(id=member_id)
        transactions = MpesaTransaction.objects.filter(member=member)
        data = [
            {
                "id": t.id,
                "amount": float(t.amount),
                "status": t.status,
                "mpesa_receipt": t.mpesa_receipt,
                "phone_number": t.phone_number,
                "transaction_date": t.transaction_date
            } for t in transactions
        ]
        return JsonResponse({"member": member.name, "contributions": data})
    except Member.DoesNotExist:
        return JsonResponse({"status": "error", "message": "Member not found"}, status=404)

def get_member_total_contributions(request, member_id):
    try:
        member = Member.objects.get(id=member_id)
        return JsonResponse({
            "member": member.name,
            "total_contributions": float(member.total_contributions)
        })
    except Member.DoesNotExist:
        return JsonResponse({"status": "error", "message": "Member not found"}, status=404)
