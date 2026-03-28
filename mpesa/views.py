from django.shortcuts import render
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
import json
from .models import Member, Contribution, MpesaTransaction
from .models import SavingGoal
from .utils import get_access_token
from .utils import lipa_na_mpesa_online
from decimal import Decimal
from django.contrib.auth.models import User
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.authtoken.models import Token
from django.contrib.auth import authenticate
from members.permissions import IsAdmin, IsTreasurer, IsMember
from .services import create_contribution
from .utils import send_payment_email


@api_view(["POST"])
def register_user(request):
    data = request.data

    username = data.get("username")
    password = data.get("password")

    if User.objects.filter(username=username).exists():
        return Response({"error": "Username already exists"}, status=400)

    user = User.objects.create_user(
        username=username,
        password=password
    )

    token = Token.objects.create(user=user)

    return Response({
        "message": "User registered successfully",
        "token": token.key
    })

@api_view(["POST"])
def login_user(request):
    data = request.data

    username = data.get("username")
    password = data.get("password")

    user = authenticate(username=username, password=password)

    if user is None:
        return Response({"error": "Invalid login credentials"}, status=401)

    token, _ = Token.objects.get_or_create(user=user)

    return Response({
        "message": "Login successful",
        "token": token.key,
        "username": user.username
    })

# Members API
def get_members(request):
    members = Member.objects.all()
    data = []

    for m in members:
        data.append({
            "id": m.id,
            "name": m.name,
            "phone_number": m.phone_number,
            "join_date": str(m.join_date),
            "total_contributions": str(m.total_contributions)
        })

    return JsonResponse(data, safe=False)

def get_member(request, id):
    try:
        member = Member.objects.get(id=id)
        data = {
            "id": member.id,
            "name": member.name,
            "phone_number": member.phone_number,
            "join_date": member.join_date
        }
        return JsonResponse(data)
    except Member.DoesNotExist:
        return JsonResponse({"error": "Member not found"}, status=404)

@csrf_exempt
def update_member(request, member_id):
    if request.method == "PUT":
        data = json.loads(request.body)

        try:
            member = Member.objects.get(id=member_id)
        except Member.DoesNotExist:
            return JsonResponse({"error": "Member not found"}, status=404)

        member.name = data.get("name", member.name)
        member.phone_number = data.get("phone_number", member.phone_number)
        member.save()

        return JsonResponse({"message": "Member updated successfully"})

    return JsonResponse({"error": "PUT required"}, status=400)

@api_view(["POST"])
@permission_classes([IsAdmin])
def add_member(request):
    if request.method == "POST":
        data = json.loads(request.body)
        name = data.get("name")
        phone_number = data.get("phone_number")
        
        if Member.objects.filter(phone_number=phone_number).exists():
            return JsonResponse({"error":"Phone already exists"}, status=400)
        
        member = Member.objects.create(name=name, phone_number=phone_number)
        return JsonResponse({"message":"Member added","id":member.id})
    
    return JsonResponse({"error":"POST required"}, status=400)

@api_view(["POST"])
@permission_classes([IsAdmin])
def delete_member(request, member_id):
    if request.method == "DELETE":
        try:
            member = Member.objects.get(id=member_id)
            member.delete()
            return JsonResponse({"message": "Member deleted successfully"})
        except Member.DoesNotExist:
            return JsonResponse({"error": "Member not found"}, status=404)
    
    return JsonResponse({"error": "DELETE required"}, status=400)

# API to get members with total contributions
def get_members_totals(request):
    members = Member.objects.all()
    data = []

    for m in members:
        data.append({
            "id": m.id,
            "name": m.name,
            "phone_number": m.phone_number,
            "join_date": m.join_date,
            "total_contributions": str(m.total_contributions)
        })

    return JsonResponse(data, safe=False)

#Contributions API
def get_contributions(request):
    contributions = list(Contribution.objects.values())
    return JsonResponse(contributions, safe=False)

@api_view(["POST"])
@permission_classes([IsTreasurer])
def add_contribution(request):
    if request.method == "POST":
        try:
            data = json.loads(request.body)
            member_id = data.get("member_id")
            amount = Decimal(str(data.get("amount")))
            goal_id = data.get("goal_id")
            try:
                member = Member.objects.get(id=member_id)
            except Member.DoesNotExist:
                return JsonResponse({"error": "Member not found"}, status=404)
            
            
            # Trigger M-PESA STK Push
            stk_response = lipa_na_mpesa_online(member.phone_number, amount)

            # Save transaction (status pending until callback)
            transaction = MpesaTransaction.objects.create(
                    member=member,
                    amount=amount,
                    phone_number=member.phone_number,
                    status="Pending",
                    merchant_request_id=stk_response.get("MerchantRequestID"),
                    checkout_request_id=stk_response.get("CheckoutRequestID")
                )
            contribution = Contribution.objects.create(member=member, amount=amount)
            #Updating the member total contributions
            member.total_contributions += Decimal(str(amount))
            member.save()
            
            if goal_id:
                try:
                    goal = SavingGoal.objects.get(id=goal_id)
                    goal.saved_amount += Decimal(str(amount))
                    goal.save()
                    goal.update_status()
                except SavingGoal.DoesNotExist:
                    pass
            
            
            return JsonResponse({
                "message": "Contribution added",
                "id": contribution.id,
                "member_id": member.id,
                "status": "success",
                "transaction_id": transaction.id,
                "member": member.name,
                "amount": str(amount),
                "goal_id": goal_id if goal_id else None,
                "merchant_request_id": stk_response.get("MerchantRequestID"),
                "checkout_request_id": stk_response.get("CheckoutRequestID"),
                "stk_response": stk_response
                
            })
        except Exception as e:
            return JsonResponse({"status": "error", "message": str(e)}, status=400)
    
    return JsonResponse({"error":"POST required"},status=400)


def get_contribution(request, id):
    try:
        contribution = Contribution.objects.get(id=id)
        data = {
            "id": contribution.id,
            "member_id": contribution.member.id,
            "amount": str(contribution.amount),
            "date": contribution.date
        }
        return JsonResponse(data)
    except Contribution.DoesNotExist:
        return JsonResponse({"error": "Contribution not found"}, status=404)

@csrf_exempt
def update_contribution(request, contribution_id):
    if request.method == "PUT":
        try:
            contribution = Contribution.objects.get(id=contribution_id)
        except Contribution.DoesNotExist:
            return JsonResponse({"error": "Contribution not found"}, status=404)

        try:
            data = json.loads(request.body)
        except json.JSONDecodeError:
            return JsonResponse({"error": "Invalid JSON"}, status=400)

        add_amount = data.get("add_amount")

        if add_amount is not None:
            try:
                contribution.amount += Decimal(str(add_amount))

            except ValueError:
                return JsonResponse({"error": "Invalid amount"}, status=400)
            
            contribution.save()

        return JsonResponse({
            "id": contribution.id,
            "member_id": contribution.member.id,
            "amount": str(contribution.amount),
            "date": contribution.date
        })

    return JsonResponse({"error": "PUT required"}, status=400)


@api_view(["POST"])
@permission_classes([IsAdmin])
def delete_contribution(request, contribution_id):
    if request.method == "DELETE":
        try:
            contribution = Contribution.objects.get(id=contribution_id)
        except Contribution.DoesNotExist:
            return JsonResponse({"error": "Contribution not found"}, status=404)

        contribution.delete()
        return JsonResponse({"message": "Contribution deleted successfully","id": contribution_id})

    return JsonResponse({"error": "DELETE required"}, status=400)

#Transactions API
def get_transactions(request):
    transactions = MpesaTransaction.objects.all()
    data = []

    for t in transactions:
        data.append({
            "id": t.id,
            "member_id": t.member.id if t.member else None,
            "phone_number": t.phone_number,
            "amount": str(t.amount),
            "mpesa_receipt": t.mpesa_receipt,
            "transaction_date": t.transaction_date,
            "status": t.status
        })

    return JsonResponse(data, safe=False)


@api_view(["POST"])
@permission_classes([IsTreasurer])
def add_transaction(request):
    if request.method == "POST":
        data = json.loads(request.body)
        phone_number = data.get("phone_number")
        amount = Decimal(str(data.get("amount")))

        
        try:
            member = Member.objects.get(phone_number=phone_number)
        except Member.DoesNotExist:
            member=None
            
        transaction = MpesaTransaction.objects.create(
           member=member,
            phone_number=phone_number,
            amount=amount,
        )

        return JsonResponse({"message": "Transaction saved", 
            "id": transaction.id,
             "member_id": transaction.member.id if transaction.member else None})

    return JsonResponse({"error": "POST required"}, status=400)


@csrf_exempt
def update_transaction(request, transaction_id):
    if request.method == "PUT":
        try:
            transaction = MpesaTransaction.objects.get(id=transaction_id)
        except MpesaTransaction.DoesNotExist:
            return JsonResponse({"error": "Transaction not found"}, status=404)

        data = json.loads(request.body)
        if "amount" in data:
            transaction.amount = Decimal(str(data["amount"]))

        if "status" in data:
            transaction.status = data["status"]

        if "phone_number" in data:
            phone_number = data["phone_number"]
            transaction.phone_number = phone_number
            try:
                member = Member.objects.get(phone_number=phone_number)
            except Member.DoesNotExist:
                member = None
            transaction.member = member
            
        transaction.save()
        return JsonResponse({
            "id": transaction.id,
            "member_id": transaction.member.id if transaction.member else None,
            "phone_number": transaction.phone_number,
            "amount": str(transaction.amount),
             "mpesa_receipt": transaction.mpesa_receipt,
            "status": transaction.status,
            "transaction_date": transaction.transaction_date
        })

    return JsonResponse({"error": "PUT required"}, status=400)

@api_view(["POST"])
@permission_classes([IsAdmin])
def delete_transaction(request, transaction_id):
    if request.method == "DELETE":
        try:
            transaction = MpesaTransaction.objects.get(id=transaction_id)
        except MpesaTransaction.DoesNotExist:
            return JsonResponse({"error": "Transaction not found"}, status=404)

        member_id = transaction.member.id if transaction.member else None
        transaction.delete()
        return JsonResponse({"message": "Transaction deleted successfully","member_id": member_id})

    return JsonResponse({"error": "DELETE required"}, status=400)

#Saving Goal API
@csrf_exempt
def get_goals(request):
    goals = SavingGoal.objects.all()
    data = []

    for g in goals:
        data.append({
            "id": g.id,
            "member_id": g.member.id,
            "name": g.name,
            "target_amount": str(g.target_amount),
            "saved_amount": str(g.saved_amount),
            "deadline": str(g.deadline)
        })

        return JsonResponse(data, safe=False)


@csrf_exempt
def add_goal(request):
    if request.method == "POST":
        data = json.loads(request.body)
        member_id = data.get("member_id")
        name = data.get("name")
        target_amount = data.get("target_amount")
        deadline = data.get("deadline")
        
        try:
            member = Member.objects.get(id=member_id)
        except Member.DoesNotExist:
            return JsonResponse({"error": "Member not found"}, status=404)

        goal = SavingGoal.objects.create(
            member=member,
            name=name,
            target_amount=target_amount,
            deadline=deadline
        )
        return JsonResponse({"message": "Goal created", "id": goal.id})

    return JsonResponse({"error": "POST required"}, status=400)

@csrf_exempt
def update_goal(request, goal_id):
    if request.method == "PUT":
        try:
            goal = SavingGoal.objects.get(id=goal_id)
        except SavingGoal.DoesNotExist:
            return JsonResponse({"error": "Goal not found"}, status=404)

        try:
            data = json.loads(request.body)
        except json.JSONDecodeError:
            return JsonResponse({"error": "Invalid JSON"}, status=400)

        data = json.loads(request.body)
        name = data.get("name")
        target_amount = data.get("target_amount")
        deadline = data.get("deadline")

        if name:
                goal.name = name
        if target_amount:
                goal.target_amount = float(target_amount)
        if deadline:
                goal.deadline = deadline    

        goal.save()

        return JsonResponse({
            "id": goal.id,
            "member_id": goal.member.id,
            "name": goal.name,
            "target_amount": str(goal.target_amount),
            "saved_amount": str(goal.saved_amount),
            "deadline": str(goal.deadline)
        })

    return JsonResponse({"error": "PUT required"}, status=400)

@csrf_exempt
def delete_goal(request, goal_id):
    if request.method == "DELETE":
        try:
            goal = SavingGoal.objects.get(id=goal_id)
        except SavingGoal.DoesNotExist:
            return JsonResponse({"error": "Goal not found"}, status=404)
        
        goal.delete()
        return JsonResponse({"message": "Goal deleted"})
    
    return JsonResponse({"error": "DELETE required"}, status=400)

def test(request):
    return JsonResponse({"message":"Helo M-pesa Engineer Ryan"})

def test_access_token(request):
    token = get_access_token()
    if token:
        return JsonResponse({"access_token": token})
    return JsonResponse({"error": "Failed to generate access token"})


@csrf_exempt
def test_stk_push(request):
    phone = request.GET.get("phone", "254700123456")
    amount = Decimal(str(request.GET.get("amount", 1)))
    result = lipa_na_mpesa_online(phone, amount)
    return JsonResponse(result)

@csrf_exempt
def stk_push_callback(request):
    if request.method == "POST":
        print("Raw body received:", request.body)
        try:
            data = json.loads(request.body)
            result = data.get("Body", {}).get("stkCallback", {})

            merchant_request_id = result.get("MerchantRequestID")
            checkout_request_id = result.get("CheckoutRequestID")
            result_code = result.get("ResultCode")
            result_desc = result.get("ResultDesc")

            amount = 0
            mpesa_receipt = ""
            phone = ""

            # Extract Callback Metadata if transaction successful
            if result_code == 0:
                items = result.get("CallbackMetadata", {}).get("Item", [])
                for item in items:
                    name = item.get("Name")
                    value = item.get("Value")
                    if name == "Amount":
                        amount = value
                    elif name == "MpesaReceiptNumber":
                        mpesa_receipt = value
                    elif name == "PhoneNumber":
                        phone = str(value)
            
            if not mpesa_receipt:
                mpesa_receipt = checkout_request_id  # Fallback if receipt not provided 
            
            # Normalize phone number
            def normalize_phone(phone):
                phone = str(phone).strip()
                if phone.startswith("0"):
                    phone = "254" + phone[1:]
                elif phone.startswith("+"):
                    phone = phone[1:]
                return phone

            phone = normalize_phone(phone)

            # Find member
            member = None
            if phone:
                try:
                    member = Member.objects.get(phone_number=phone)
                except Member.DoesNotExist:
                    member = None
                
                        # Creating a duplicate payment protection
            existing_txn = MpesaTransaction.objects.filter(mpesa_receipt=mpesa_receipt).first()

            if existing_txn:
                print("⚠️ Duplicate MPESA callback ignored:", mpesa_receipt)
                return JsonResponse({"ResultCode": 0, "ResultDesc": "Duplicate Ignored"})
            # Save transaction
            transaction = MpesaTransaction.objects.create(
                member=member,
                amount=amount,
                mpesa_receipt=mpesa_receipt,
                phone_number=phone,
                merchant_request_id=merchant_request_id,
                checkout_request_id=checkout_request_id,
                result_code=result_code,
                result_desc=result_desc,
                status="Success" if result_code == 0 else "Failed"
            )

            # Update member total contributions
            if member and result_code == 0 and not existing_txn :
                Contribution.objects.create(
                    member=member,
                    amount=Decimal(str(amount)),
                    payment_method="MPESA",
                    reference=mpesa_receipt
                )
                member.total_contributions += Decimal(str(amount))
                member.save()
                send_payment_email(member.email, amount, "success")
                resp_desc = "Accepted - Success"
            elif member and result_code != 0:
                send_payment_email(member.email, amount, "failed")
                resp_desc = "Accepted - Failed"
            
            else:
            # Member not found
                resp_desc = "Accepted - Member Not Found"


            return JsonResponse({"ResultCode": 0, "ResultDesc": resp_desc})

        except Exception as e:
            print("Error processing STK callback:", e)
            return JsonResponse({"ResultCode": 1, "ResultDesc": "Failed"})

    return JsonResponse({"ResultCode": 1, "ResultDesc": "Invalid request"})
