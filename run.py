"""Convenient local launcher. Generated secret and DB are ignored by Git."""
import os
from pathlib import Path
import secrets
from app import create_app
from database import init_db


def local_app():
    directory = Path(__file__).parent / 'instance'
    directory.mkdir(exist_ok=True)
    secret_file = directory / 'development-secret'
    if not os.environ.get('SECRET_KEY'):
        try:
            with secret_file.open('x', encoding='utf-8') as handle:
                handle.write(secrets.token_hex(32))
        except FileExistsError:
            pass
        os.environ['SECRET_KEY'] = secret_file.read_text(
            encoding='utf-8').strip()
    app = create_app()
    with app.app_context():
        init_db()
    return app


if __name__ == '__main__':
    local_app().run(host='127.0.0.1', port=5000, debug=False)
