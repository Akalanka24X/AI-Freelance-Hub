
import pyodbc

from app.db import get_connection


def main():
    connection = None
    cursor = None

    try:
        print("Connecting to SQL Server...")

        connection = get_connection()
        cursor = connection.cursor()

        print("\nConnection successful!")

        # Check connected server and database
        cursor.execute("""
            SELECT
                @@SERVERNAME AS ServerName,
                DB_NAME() AS DatabaseName
        """)

        result = cursor.fetchone()

        print(f"SQL Server: {result.ServerName}")
        print(f"Database: {result.DatabaseName}")

        # Count database tables
        cursor.execute("""
    SELECT COUNT(*)
    FROM sys.tables
    WHERE schema_id = SCHEMA_ID('dbo')
      AND is_ms_shipped = 0
      AND name <> N'sysdiagrams'
""")

        table_count = cursor.fetchone()[0]

        print(f"\nTotal database tables: {table_count}")

        # Display actual table names
        cursor.execute("""
    SELECT name
    FROM sys.tables
    WHERE schema_id = SCHEMA_ID('dbo')
      AND is_ms_shipped = 0
      AND name <> N'sysdiagrams'
    ORDER BY name
""")

        print("\nAvailable database tables:")

        for row in cursor.fetchall():
            print(f"- {row.name}")

        if table_count == 17:
            print("\nDATABASE VERIFICATION PASSED!")
        else:
            print(
                f"\nWARNING: Expected 17 tables, found {table_count}."
            )

    except pyodbc.Error as error:
        print("\nDATABASE CONNECTION FAILED!")
        print(f"Error: {error}")

    except Exception as error:
        print("\nAPPLICATION ERROR!")
        print(f"Error: {error}")

    finally:
        if cursor:
            cursor.close()

        if connection:
            connection.close()


if __name__ == "__main__":
    main()
