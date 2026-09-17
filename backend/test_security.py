import urllib.request
import urllib.error
import json

BASE_URL = "http://127.0.0.1:5000"

def post_json(url, payload, headers=None):
    if headers is None:
        headers = {}
    headers["Content-Type"] = "application/json"
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as err:
        return err.code, json.loads(err.read().decode("utf-8"))

def get_json(url, headers=None):
    if headers is None:
        headers = {}
    req = urllib.request.Request(url, headers=headers, method="GET")
    try:
        with urllib.request.urlopen(req) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as err:
        return err.code, json.loads(err.read().decode("utf-8"))

print("=== 1. TESTING SQL INJECTION ATTEMPTS ===")
status, res = post_json(f"{BASE_URL}/login", {
    "email": "admin' OR '1'='1",
    "password": "' OR '1'='1",
    "role": "patient"
})
print("Payload: admin' OR '1'='1 -> Status:", status, "Response:", res)
assert status == 401, f"Expected 401, got {status}"

status, res = post_json(f"{BASE_URL}/api/doctor/login", {
    "email": "admin' OR '1'='1",
    "password": "' OR '1'='1"
})
print("Doctor login SQL injection -> Status:", status, "Response:", res)
assert status == 401, f"Expected 401, got {status}"

print("\n=== 2. TESTING NORMAL PATIENT LOGIN ===")
status, patient_res = post_json(f"{BASE_URL}/login", {
    "email": "samir@gmail.com",
    "password": "12345",
    "role": "patient"
})
print("Patient login -> Status:", status, "Role:", patient_res.get("role"), "Token present:", bool(patient_res.get("token")))
assert status == 200
patient_token = patient_res["token"]

print("\n=== 3. TESTING NORMAL DOCTOR LOGIN ===")
status, doc_res = post_json(f"{BASE_URL}/api/doctor/login", {
    "email": "dr.samir@cardio.org",
    "password": "doctorPassword123"
})
print("Doctor login -> Status:", status, "Role:", doc_res.get("role"), "Token present:", bool(doc_res.get("token")))
assert status == 200
doc_token = doc_res["token"]

print("\n=== 4. TESTING NORMAL ADMIN LOGIN ===")
status, admin_res = post_json(f"{BASE_URL}/login", {
    "email": "admin@cardio.org",
    "password": "adminPassword123",
    "role": "admin"
})
print("Admin login -> Status:", status, "Role:", admin_res.get("role"), "Token present:", bool(admin_res.get("token")))
assert status == 200
admin_token = admin_res["token"]

print("\n=== 5. TESTING RBAC / UNAUTHORIZED ROUTE ACCESS ===")
# 5a. Unauthenticated access to Doctor routes
status, res = get_json(f"{BASE_URL}/api/doctor/patients")
print("Unauthenticated access to /api/doctor/patients -> Status:", status, "Response:", res)
assert status == 401, f"Expected 401, got {status}"

# 5b. Patient token accessing Doctor routes
status, res = get_json(f"{BASE_URL}/api/doctor/patients", headers={"Authorization": f"Bearer {patient_token}"})
print("Patient token accessing /api/doctor/patients -> Status:", status, "Response:", res)
assert status == 403, f"Expected 403, got {status}"

# 5c. Doctor token accessing Doctor routes
status, res = get_json(f"{BASE_URL}/api/doctor/patients", headers={"Authorization": f"Bearer {doc_token}"})
print("Doctor token accessing /api/doctor/patients -> Status:", status, "Found patients count:", len(res))
assert status == 200

# 5d. Patient token accessing Admin routes
status, res = get_json(f"{BASE_URL}/api/admin/users", headers={"Authorization": f"Bearer {patient_token}"})
print("Patient token accessing /api/admin/users -> Status:", status, "Response:", res)
assert status == 403, f"Expected 403, got {status}"

# 5e. Doctor token accessing Admin routes
status, res = get_json(f"{BASE_URL}/api/admin/users", headers={"Authorization": f"Bearer {doc_token}"})
print("Doctor token accessing /api/admin/users -> Status:", status, "Response:", res)
assert status == 403, f"Expected 403, got {status}"

# 5f. Admin token accessing Admin routes
status, res = get_json(f"{BASE_URL}/api/admin/users", headers={"Authorization": f"Bearer {admin_token}"})
print("Admin token accessing /api/admin/users -> Status:", status, "Total users in system:", res.get("total_users"))
assert status == 200

print("\n=== 6. TESTING PREDICTION HISTORY ACCESS CONTROL ===")
# Patient 1 accessing Patient 1 history -> 200
status, res = get_json(f"{BASE_URL}/history/1", headers={"Authorization": f"Bearer {patient_token}"})
print("Patient 1 accessing their own history -> Status:", status, "Records count:", len(res))
assert status == 200

# Patient 1 accessing Patient 2 history -> 403 Forbidden
status, res = get_json(f"{BASE_URL}/history/2", headers={"Authorization": f"Bearer {patient_token}"})
print("Patient 1 accessing Patient 2 history -> Status:", status, "Response:", res)
assert status == 403, f"Expected 403, got {status}"

# Doctor accessing Patient 2 history -> 200
status, res = get_json(f"{BASE_URL}/history/2", headers={"Authorization": f"Bearer {doc_token}"})
print("Doctor accessing Patient 2 history -> Status:", status, "Records count:", len(res))
assert status == 200

print("\n=== ALL SECURITY VERIFICATION TESTS PASSED SUCCESSFULLY! ===")
