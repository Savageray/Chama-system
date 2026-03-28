# mpesa/utils.py

import requests
from requests.auth import HTTPBasicAuth
from django.conf import settings
import base64
from datetime import datetime
from django.core.mail import send_mail

def get_access_token():
    """
    Generates M-PESA Daraja access token.
    Returns the token string if successful, else returns None.
    """

    consumer_key = settings.MPESA_CONSUMER_KEY
    consumer_secret = settings.MPESA_CONSUMER_SECRET
    api_url = "https://sandbox.safaricom.co.ke/oauth/v1/generate?grant_type=client_credentials"

    try:
        response = requests.get(api_url, auth=HTTPBasicAuth(consumer_key, consumer_secret))
        response.raise_for_status()
        token_data = response.json()
        access_token = token_data.get("access_token")
        return access_token
    except requests.exceptions.RequestException as e:
        print("Error generating access token:", e)
        return None


def lipa_na_mpesa_online(phone_number, amount):
    """
    Initiates STK Push to a given phone number with the specified amount.
    Returns response from M-PESA API.
    """
    access_token = get_access_token()
    if not access_token:
        return {"error": "Could not get access token"}

    api_url = "https://sandbox.safaricom.co.ke/mpesa/stkpush/v1/processrequest"

    shortcode = settings.MPESA_SHORTCODE
    passkey = settings.MPESA_PASSKEY
    timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
    # Encode password: Base64(Shortcode + Passkey + Timestamp)
    data_to_encode = shortcode + passkey + timestamp
    password = base64.b64encode(data_to_encode.encode('utf-8')).decode('utf-8')

    headers = {
        "Authorization": f"Bearer {access_token}",
        "Content-Type": "application/json"
    }

    payload = {
        "BusinessShortCode": shortcode,
        "Password": password,
        "Timestamp": timestamp,
        "TransactionType": "CustomerPayBillOnline",
        "Amount": amount,
        "PartyA": phone_number,       # Customer phone number
        "PartyB": shortcode,          # Business shortcode
        "PhoneNumber": phone_number,  # Customer phone number
        "CallBackURL": "https://baccate-bousy-gertha.ngrok-free.dev/mpesa/callback/",
        "AccountReference": "CHAMA001",
        "TransactionDesc": "Chama Contribution"
    }

    try:
        response = requests.post(api_url, json=payload, headers=headers)
        return response.json()
    except requests.exceptions.RequestException as e:
        return {"error": str(e)}
    
    
def send_payment_email(email, amount, status):
    if status == "success":
        message = f"Your payment of KES {amount} was successful. Thank you for contributing."
        subject = "Payment Successful"
    else:
        message = f"Your payment of KES {amount} failed. Please try again."
        subject = "Payment Failed"

    send_mail(
        subject,
        message,
        settings.EMAIL_HOST_USER,
        [email],
        fail_silently=False,
    )