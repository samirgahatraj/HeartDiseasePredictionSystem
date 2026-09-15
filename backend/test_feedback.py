import requests


url = "http://127.0.0.1:5000/feedback"


data = {

"user_id":1,

"message":"The prediction system is easy to use",

"rating":5

}


response = requests.post(
    url,
    json=data
)


print(response.status_code)

print(response.json())