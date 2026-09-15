import requests


url = "http://127.0.0.1:5000/history/1"


response = requests.get(url)


print("Status Code:", response.status_code)

print("Response:")

print(response.text)