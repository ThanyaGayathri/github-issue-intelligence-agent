
import psycopg

from config.settings import settings


def get_connection():
    return psycopg.connect(
        host=settings.postgres_host,
        port=settings.postgres_port,
        dbname=settings.postgres_db,
        user=settings.postgres_user,
        password=settings.postgres_password,
        connect_timeout=10,
        options="-c timezone=UTC",
    )
    

def get_readonly_connection():
    """Database connection exclusively for the AI agent."""

    return psycopg.connect(
        host=settings.postgres_host,
        port=settings.postgres_port,
        dbname=settings.postgres_db,
        user=settings.postgres_readonly_user,
        password=settings.postgres_readonly_password,
        connect_timeout=10,
        options=(
            "-c timezone=UTC "
            "-c default_transaction_read_only=on "
            f"-c statement_timeout={settings.sql_timeout_ms}"
        ),
    )



if __name__ == "__main__":
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT current_database(), current_user, NOW()"
            )

            result = cur.fetchone()

            print("Database connection successful")
            print("Database:", result[0])
            print("User:", result[1])
            print("Current time:", result[2])
