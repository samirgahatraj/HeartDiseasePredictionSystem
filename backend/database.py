import mysql.connector


def get_connection():

    connection = mysql.connector.connect(

        host="localhost",

        user="root",

        password="Root@0730",

        database="heart_disease_db"

    )

    return connection