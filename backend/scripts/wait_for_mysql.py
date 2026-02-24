import os
import time

import pymysql


def main() -> None:
    host = os.getenv("MYSQL_HOST", "mysql")
    port = int(os.getenv("MYSQL_PORT", "3306"))
    user = os.getenv("MYSQL_USER", "faceclock")
    password = os.getenv("MYSQL_PASSWORD", "faceclock")

    deadline = time.time() + 60
    while time.time() < deadline:
        try:
            conn = pymysql.connect(host=host, port=port, user=user, password=password)
            conn.close()
            print("MySQL is ready")
            return
        except Exception:
            time.sleep(2)

    raise SystemExit("MySQL not ready after 60s")


if __name__ == "__main__":
    main()
