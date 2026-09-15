import requests


url = "http://127.0.0.1:5000/register"


data = {

    "name": "Samir",

    "email": "samir@gmail.com",

    "password": "12345",

    "role": "patient"

}


response = requests.post(
    url,
    json=data
)


print("Status Code:", response.status_code)
print("Response:", response.text)