from datetime import datetime, timedelta
from django.http import HttpResponse, JsonResponse
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework_simplejwt.tokens import AccessToken
import xmltodict
from dicttoxml import dicttoxml
from .utils import API_KEYS, mock_generate_api_key
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework.permissions import IsAuthenticated

from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework import exceptions
from rest_framework_simplejwt.exceptions import InvalidToken, TokenError


# Base Configuration

BASE_URL = "http://127.0.0.1:8000/api"


# Dummy Voucher Data
VOUCHERS = {
    "VCHR12345678": {
        "customer_name": "Atong Abraham",
        "phone_number": "0772123456",
        "national_id": "CF12345678J",
        "currency": "UGX",
        "amount": 50000,
        "voucher_status": "valid",
        "transaction_id": "123456789012",
        "expires_at": datetime.now() + timedelta(minutes=30),
        "redeemed": False
    },
    "VCHR12345679": {
        "customer_name": "Abraham",
        "phone_number": "0772123457",
        "national_id": "CF12345678A",
        "currency": "UGX",
        "amount": 50000,
        "voucher_status": "valid",
        "transaction_id": "123456789013",
        "expires_at": datetime.now() + timedelta(minutes=30),
        "redeemed": False
    },
    "VCHR12345677": {
        "customer_name": "Customer",
        "phone_number": "0772123455",
        "national_id": "CF12345678Q",
        "currency": "UGX",
        "amount": 10000,
        "voucher_status": "valid",
        "transaction_id": "123456789014",
        "expires_at": datetime.now() + timedelta(minutes=30),
        "redeemed": False
    }
}



# Create a simple mock user class
class MockUser:
    def __init__(self, phone_number):
        self.phone_number = phone_number
        self.is_authenticated = True 

class PhoneJWTAuthentication(JWTAuthentication):
    """Custom JWT authentication that only checks phone_number from token"""
    def authenticate(self, request):
        header = self.get_header(request)
        if header is None:
            return None

        raw_token = self.get_raw_token(header)
        if raw_token is None:
            return None

        try:
            validated_token = self.get_validated_token(raw_token)
        except TokenError as e:
            raise InvalidToken(e.args[0])

        # Extract phone number manually
        phone_number = validated_token.get('phone_number')
        if not phone_number:
            raise exceptions.AuthenticationFailed(
                "Token missing 'phone_number'", code="invalid_token"
            )

        # Return mock user object instead of dict
        user = MockUser(phone_number)
        return (user, validated_token)
    
# Utility Functions

def xml_response(data_dict, root='tpsResponse'):
    """Helper to build XML response"""
    xml = dicttoxml(data_dict, custom_root=root, attr_type=False)
    return HttpResponse(xml, content_type='application/xml')


# Root API Directory
def api_root(request):
    base_url = f"http://{request.get_host()}"
    urls = {
        "Validate Voucher (JSON)": f"{base_url}/wallet_api/validate-voucher-json/",
        "Redeem Voucher (JSON)": f"{base_url}/wallet_api/redeem-voucher-json/",
        "Validate Voucher (XML)": f"{base_url}/wallet_api/validate-voucher-xml/",
        "Redeem Voucher (XML)": f"{base_url}/wallet_api/redeem-voucher-xml/",
        "Auth Token": f"{base_url}/wallet_api/auth/token/",
        "Generate API Key": f"{base_url}/wallet_api/generate_api_key/"
    }
    return JsonResponse(urls)


# JWT Token Generator
@api_view(['POST'])
@authentication_classes([])
@permission_classes([AllowAny])
def get_token(request):
    phone_number = request.data.get('phone_number')
    client_secret = request.data.get('client_secret')

    if client_secret != "superSecretKey":
        return Response({"status": "fail", "message": "Invalid client_secret"}, status=401)

    matching_voucher = next((v for v in VOUCHERS.values() if v["phone_number"] == phone_number), None)
    if not matching_voucher:
        return Response({"status": "fail", "message": "Phone number not registered"}, status=401)

    token = AccessToken()
    token['phone_number'] = phone_number
    token.set_exp(lifetime=timedelta(seconds=2000))

    return Response({
        "status": "success",
        "access_token": str(token),
        "token_type": "Bearer",
        "expires_in": 2000
    })

# REAL JSON FLOW

@api_view(['POST'])
@authentication_classes([PhoneJWTAuthentication])
@permission_classes([IsAuthenticated])
def validate_voucher_json(request):
    """Validate voucher (JWT protected)"""
    mobile_number = request.data.get('mobile_number')
    national_id = request.data.get('national_id')
    voucher_code = request.data.get('voucher_code')
    response_format = request.data.get('format', 'json').lower()

    # Access user info from token (phone_number)
    token_phone = getattr(request.user, 'phone_number', None)

    voucher = VOUCHERS.get(voucher_code)
    if not voucher:
        data = {"status": "fail", "message": "Voucher not found"}
    elif voucher['redeemed']:
        data = {"status": "fail", "message": "Voucher already redeemed"}
    elif datetime.now() > voucher['expires_at']:
        data = {"status": "fail", "message": "Voucher expired"}
    elif voucher['phone_number'] != mobile_number or voucher['national_id'] != national_id:
        data = {"status": "fail", "message": "Voucher does not belong to this client"}
    elif voucher['phone_number'] != token_phone:
        data = {"status": "fail", "message": "Token does not match voucher owner"}
    else:
        data = {"status": "success", "message": "Voucher validation successful", "data": voucher}

    if response_format == 'xml':
        return xml_response(data, root='response')
    return Response(data)


@api_view(['POST'])
@authentication_classes([PhoneJWTAuthentication])
@permission_classes([IsAuthenticated])
def redeem_voucher_json(request):
    """Redeem voucher (JWT protected)"""
    mobile_number = request.data.get('mobile_number', '').strip()
    national_id = request.data.get('national_id', '').strip()
    voucher_code = request.data.get('voucher_code', '').strip()
    response_format = request.data.get('format', 'json').lower()

    # Access user info from token
    token_phone = getattr(request.user, 'phone_number', None)

    voucher = VOUCHERS.get(voucher_code)
    if not voucher:
        data = {"status": "fail", "message": "Voucher not found"}
    elif voucher['redeemed']:
        data = {"status": "fail", "message": "Voucher already redeemed"}
    elif datetime.now() > voucher['expires_at']:
        data = {"status": "fail", "message": "Voucher expired"}
    elif voucher['phone_number'] != mobile_number or voucher['national_id'] != national_id:
        data = {"status": "fail", "message": "Voucher does not belong to this client"}
    elif voucher['phone_number'] != token_phone:
        data = {"status": "fail", "message": "Token does not match voucher owner"}
    else:
        voucher['redeemed'] = True
        data = {
            "status": "success",
            "message": "Voucher redeemed successfully",
            "data": {
                "customer_name": voucher['customer_name'],
                "amount": voucher['amount'],
                "currency": voucher['currency'],
                "transaction_status": "completed",
                "transaction_reference": "TXN" + voucher['transaction_id']
            }
        }

    if response_format == 'xml':
        return xml_response(data, root='response')
    return Response(data)


# MOCK XML TPS FLOW
@api_view(['PUT'])
@authentication_classes([])
@permission_classes([AllowAny])
def generate_api_key(request):
    api_key_data = mock_generate_api_key()
    xml_response_data = f"""
    <tpsResponse>
        <apiKey>
            <key>{api_key_data['key']}</key>
            <created>{api_key_data['created']}</created>
            <expires>{api_key_data['expires']}</expires>
        </apiKey>
        <responseCode>OK</responseCode>
        <responseMessage>API Key Generated Successfully (Mock)</responseMessage>
    </tpsResponse>
    """
    return HttpResponse(xml_response_data, content_type='application/xml')


def check_api_key(request):
    api_key = request.headers.get("apiKey")
    if not api_key or api_key not in API_KEYS:
        return False, "Invalid API Key"
    if datetime.now() > API_KEYS[api_key]["expires"]:
        return False, "API Key expired"
    return True, ""


# Validate Voucher

@api_view(['POST'])
@authentication_classes([])
@permission_classes([AllowAny])
def validate_voucher_xml(request):
    valid, msg = check_api_key(request)
    if not valid:
        return xml_response({"status": "failed", "message": msg})

    data = xmltodict.parse(request.body).get('tpsRequest', {})
    voucher_code = data.get('voucherCode')
    mobile = data.get('mobileNumber')
    national_id = data.get('nationalId')

    voucher = VOUCHERS.get(voucher_code)
    if voucher:
        response = f"""
        <tpsResponse>
            <status>success</status>
            <request_id>REQ-MOCK-VAL-001</request_id>
            <message>Voucher validation successful (mocked)</message>
            <data>
                <customerName>{voucher['customer_name']}</customerName>
                <mobile_number>{mobile}</mobile_number>
                <national_id>{national_id}</national_id>
                <currency>{voucher['currency']}</currency>
                <amount>{voucher['amount']}</amount>
                <voucher_status>{voucher['voucher_status']}</voucher_status>
                <transaction_id>{voucher['transaction_id']}</transaction_id>
            </data>
        </tpsResponse>
        """
    else:
        response = """
        <tpsResponse>
            <status>failed</status>
            <message>Invalid voucher code (mocked)</message>
        </tpsResponse>
        """
    return HttpResponse(response, content_type='application/xml')


# Redeem Voucher
@api_view(['POST'])
@authentication_classes([])
@permission_classes([AllowAny])
def redeem_voucher_xml(request):
    valid, msg = check_api_key(request)
    if not valid:
        return xml_response({"status": "failed", "message": msg})

    try:
        req_dict = xmltodict.parse(request.body)
        tps_request = req_dict.get('tpsRequest', {})

        mobile = tps_request.get('mobileNumber')
        national_id = tps_request.get('nationalId')
        voucher_code = tps_request.get('voucherCode')
        transaction_id = tps_request.get('transactionId')

        # Validate voucher
        voucher = VOUCHERS.get(voucher_code)
        if not voucher:
            return xml_response({"status": "failed", "message": "Voucher not found"})
        if voucher['redeemed']:
            return xml_response({"status": "failed", "message": "Voucher already redeemed"})

        # Redeem voucher
        voucher['redeemed'] = True
        response_xml = f"""
        <tpsResponse>
            <status>success</status>
            <request_id>REQ-MOCK-RED-001</request_id>
            <message>Voucher redeemed successfully (mocked)</message>
            <data>
                <customerName>{voucher['customer_name']}</customerName>
                <mobile_number>{mobile}</mobile_number>
                <national_id>{national_id}</national_id>
                <currency>{voucher['currency']}</currency>
                <amount>{voucher['amount']}</amount>
                <voucher_status>redeemed</voucher_status>
                <transaction_id>{transaction_id}</transaction_id>
                <redeemed_at>{datetime.now().strftime("%Y-%m-%d %H:%M:%S")}</redeemed_at>
            </data>
        </tpsResponse>
        """
        return HttpResponse(response_xml, content_type='application/xml')

    except Exception as e:
        return xml_response({"status": "failed", "message": str(e)})