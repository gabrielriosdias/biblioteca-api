from .autores import autores_bp
from .livros import livros_bp
from .auth import auth_bp

# Autor: Gabriel Rios da Silva Dias


def register_blueprints(app):
    app.register_blueprint(auth_bp)
    app.register_blueprint(autores_bp)
    app.register_blueprint(livros_bp)