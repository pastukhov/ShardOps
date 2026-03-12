from .config import get_settings
from .server import create_mcp_server


def main() -> None:
    settings = get_settings()
    server = create_mcp_server(settings=settings)
    server.run(transport=settings.transport)


if __name__ == "__main__":
    main()
