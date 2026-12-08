import os
from datetime import timedelta
from flask import Flask, jsonify # type: ignore
from flask_jwt_extended import JWTManager # type: ignore
from database import init_db
from routes import register_blueprints

# Autor: Gabriel Rios da Silva Dias


def create_app():
    app = Flask(__name__)
    app.config["JWT_SECRET_KEY"] = os.environ.get(
        "JWT_SECRET_KEY", "chave-secreta-biblioteca-gabriel-rios"
    )
    app.config["JWT_ACCESS_TOKEN_EXPIRES"] = timedelta(hours=2)

    init_db()
    JWTManager(app)
    register_blueprints(app)

    @app.errorhandler(400)
    def bad_request(error):
        return jsonify({"erro": "Requisicao invalida", "detalhes": str(error)}), 400

    @app.errorhandler(404)
    def not_found(error):
        return jsonify({"erro": "Recurso nao encontrado"}), 404

    @app.errorhandler(405)
    def method_not_allowed(error):
        return jsonify({"erro": "Metodo HTTP nao permitido para esta rota"}), 405

    @app.errorhandler(500)
    def internal_error(error):
        return jsonify({"erro": "Erro interno no servidor"}), 500

    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)