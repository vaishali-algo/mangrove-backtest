import requests
import os
import time
import json
import hashlib
import hmac 
import base64
import urllib.parse

#public
data1 = requests.get('https://api.kraken.com/0/public/Assets').json()
# print(data1['result'])


API_KEY = os.environ.get('KRAKEN_TRADE_API_KEY')
PRIVATE_KEY = os.environ.get("KRAKEN_TRADE_PRIVATE_KEY")
api_nonce = str(int(time.time()*1000))


# info
# https://support.kraken.com/hc/en-us/articles/360025180232-REST-API-command-line-client-Python-
# https://docs.kraken.com/api/blog/cl-ord-id/
# api_domain = "https://api.vip.uat.lobster.kraken.com/"
# api_option = "0/private/AddOrder"
# api_url = api_domain+api_option


# API URL
api_domain = "https://api.vip.uat.lobster.kraken.com"
# Define the URI path for the Kraken API request
uri_path = "/0/private/Balance"


data = {
    "nonce": api_nonce,
    "validate": True
}


# Encode the data for the request
postdata = urllib.parse.urlencode(data)
encoded = (str(data['nonce']) + postdata).encode()

# Create a message to be signed
message = uri_path.encode() + hashlib.sha256(encoded).digest()

# Create the HMAC signature
mac = hmac.new(base64.b64decode(PRIVATE_KEY), message, hashlib.sha512)
sigdigest = base64.b64encode(mac.digest())

# Create headers for the request
headers = {}
headers['API-Key'] = API_KEY
headers['API-Sign'] = sigdigest.decode()

# Make the POST request
# Note that the data below is what is sent in the HTTP request.
req = requests.post(api_domain + uri_path, headers=headers, data={
    'nonce': api_nonce,
    'validate': True
})
# req = requests.post(api_domain + uri_path, headers=headers, data={
#     'nonce': api_nonce,
#     'ordertype': 'limit',
#     'type': 'buy',
#     'volume': '1',
#     'pair': 'btcusd',
#     'price': '58626.4',
#     'validate': True
# })

# Print the result
print(req.json())


