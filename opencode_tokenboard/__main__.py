"""python -m entrypoint."""
from .server import run_server
from .config import server_port

if __name__ == "__main__":
    run_server(server_port())
