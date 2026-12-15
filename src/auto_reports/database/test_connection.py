from auto_reports.database.connection import get_connection


try:
    connection = get_connection()

    print("PostgreSQL connected successfully!")

    with connection.cursor() as cursor:

        cursor.execute("SELECT current_database();")

        result = cursor.fetchone()

        print("Connected database:", result[0])

    connection.close()

except Exception as error:

    print("Database connection failed:", error)