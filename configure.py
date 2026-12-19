from pathlib import Path
from getpass import getpass
import secrets

path = Path(__file__).with_name(".env")
if path.exists():
    raise SystemExit("Existing .env preserved. Edit it directly.")
dsn = (
    input("Oracle DSN [localhost:1521/XEPDB1] ").strip() or "localhost:1521/XEPDB1"
)
user = input("Oracle schema [jobportal] ").strip() or "jobportal"
password = getpass("Oracle schema password: ")
if not password:
    raise SystemExit("Password required.")


def quoted(value):
    return "'" + value.replace("\\", "\\\\").replace("'", "\\'") + "'"


with path.open("x", encoding="utf8") as out:
    for k, v in dict(
        DEBUG="1",
        SECRET_KEY=secrets.token_urlsafe(64),
        ORACLE_DSN=dsn,
        ORACLE_USER=user,
        ORACLE_PASSWORD=password,
    ).items():
        print(k + "=" + quoted(v), file=out)
print("Local settings saved to .env")
