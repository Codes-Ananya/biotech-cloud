import psycopg2
from config.local_config import config

def get_connection():
    try:
        conn = psycopg2.connect(
            host=config["host"],
            port=config["port"],
            user=config["user"],
            password=config["password"],
            database=config["database"]
        )
        return conn
    except Exception as e:
        print("Error connecting to PostgreSQL database:", e)
        return None
