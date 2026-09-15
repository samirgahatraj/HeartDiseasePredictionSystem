import requests


url = "http://127.0.0.1:5000/login"


data = {

    "email": "samir@gmail.com",

    "password": "12345"

}


response = requests.post(
    url,
    json=data
)


print("Status Code:", response.status_code)

print(response.json())