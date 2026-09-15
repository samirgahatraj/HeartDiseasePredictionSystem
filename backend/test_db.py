from database import get_connection


db = get_connection()

print("Database Connected Successfully")

db.close()