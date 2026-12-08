from flask import Blueprint, request, jsonify
from flask_jwt_extended import (
    create_access_token,
    jwt_required,
    get_jwt_identity,
    get_jwt,
)
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3
from database import get_connection

# Autor: Gabriel Rios da Silva Dias
auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/cadastro", methods=["POST"])
def cadastrar_usuario():
    dados = request.get_json(silent=True) or {}
    nome = (dados.get("nome") or "").strip()
    email = (dados.get("email") or "").strip().lower()
    senha = dados.get("senha") or ""
    perfil = (dados.get("perfil") or "usuario").strip().lower()

    if not nome or not email or not senha:
        return jsonify(
            {"erro": "Campos 'nome', 'email' e 'senha' sao obrigatorios."}
        ), 400

    if perfil not in ("usuario", "administrador"):
        return jsonify(
            {"erro": "O campo 'perfil' deve ser 'usuario' ou 'administrador'."}
        ), 400

    senha_hash = generate_password_hash(senha)

    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO usuarios (nome, email, senha, perfil) VALUES (?, ?, ?, ?)",
            (nome, email, senha_hash, perfil),
        )
        conn.commit()
        usuario_id = cursor.lastrowid
        conn.close()

        return jsonify(
            {
                "mensagem": "Usuario cadastrado com sucesso.",
                "usuario": {
                    "id": usuario_id,
                    "nome": nome,
                    "email": email,
                    "perfil": perfil,
                },
            }
        ), 201
    except sqlite3.IntegrityError:
        return jsonify({"erro": "Ja existe um usuario cadastrado com este email."}), 409
    except sqlite3.Error as exc:
        return jsonify({"erro": f"Erro no banco de dados: {exc}"}), 500


@auth_bp.route("/login", methods=["POST"])
def login():
    dados = request.get_json(silent=True) or {}
    email = (dados.get("email") or "").strip().lower()
    senha = dados.get("senha") or ""

    if not email or not senha:
        return jsonify({"erro": "Campos 'email' e 'senha' sao obrigatorios."}), 400

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, nome, email, senha, perfil FROM usuarios WHERE email = ?",
        (email,),
    )
    usuario = cursor.fetchone()
    conn.close()

    if not usuario or not check_password_hash(usuario["senha"], senha):
        return jsonify({"erro": "Credenciais invalidas."}), 401

    token = create_access_token(
        identity=str(usuario["id"]),
        additional_claims={
            "nome": usuario["nome"],
            "email": usuario["email"],
            "perfil": usuario["perfil"],
        },
    )

    return jsonify(
        {
            "mensagem": "Login realizado com sucesso.",
            "access_token": token,
            "usuario": {
                "id": usuario["id"],
                "nome": usuario["nome"],
                "email": usuario["email"],
                "perfil": usuario["perfil"],
            },
        }
    ), 200


@auth_bp.route("/perfil", methods=["GET"])
@jwt_required()
def perfil_autenticado():
    usuario_id = get_jwt_identity()
    claims = get_jwt()

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, nome, email, perfil FROM usuarios WHERE id = ?",
        (usuario_id,),
    )
    usuario = cursor.fetchone()
    conn.close()

    if not usuario:
        return jsonify({"erro": "Usuario nao encontrado."}), 404

    return jsonify(
        {
            "usuario": {
                "id": usuario["id"],
                "nome": usuario["nome"],
                "email": usuario["email"],
                "perfil": claims.get("perfil", usuario["perfil"]),
            }
        }
    ), 200