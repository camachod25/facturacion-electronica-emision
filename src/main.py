from src.composition.config import get_config
from src.infrastructure.http.flask_app import create_app

app = create_app()
config = get_config()

if __name__ == "__main__":
    app.run(
        debug=config.flask_env == "development",
        host="0.0.0.0",
        port=config.flask_port,
    )
