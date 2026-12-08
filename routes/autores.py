from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt
import sqlite3
from database import get_connection

# Autor: Gabriel Rios da Silva Dias
autores_bp = Blueprint("autores", __name__, url_prefix="/autores")


def _exigir_admin():
    claims = get_jwt()
    if claims.get("perfil") != "administrador":
        return jsonify(
            {"erro": "Acesso negado. Apenas administradores podem realizar esta acao."}
        ), 403
    return None


@autores_bp.route("", methods=["GET"])
def listar_autores():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, nome, nacionalidade FROM autores ORDER BY id ASC")
    autores = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return jsonify(autores), 200


@autores_bp.route("/<int:autor_id>", methods=["GET"])
def consultar_autor(autor_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, nome, nacionalidade FROM autores WHERE id = ?", (autor_id,)
    )
    autor = cursor.fetchone()
    conn.close()

    if not autor:
        return jsonify({"erro": "Autor nao encontrado."}), 404

    return jsonify(dict(autor)), 200


@autores_bp.route("", methods=["POST"])
@jwt_required()
def cadastrar_autor():
    negado = _exigir_admin()
    if negado:
        return negado

    dados = request.get_json(silent=True) or {}
    nome = (dados.get("nome") or "").strip()
    nacionalidade = dados.get("nacionalidade")
    if nacionalidade is not None:
        nacionalidade = str(nacionalidade).strip() or None

    if not nome:
        return jsonify({"erro": "O campo 'nome' e obrigatorio."}), 400

    try:
        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO autores (nome, nacionalidade) VALUES (?, ?)",
            (nome, nacionalidade),
        )
        conn.commit()
        novo_id = cursor.lastrowid
        cursor.execute(
            "SELECT id, nome, nacionalidade FROM autores WHERE id = ?", (novo_id,)
        )
        autor = dict(cursor.fetchone())
        conn.close()
        return jsonify(autor), 201
    except sqlite3.Error as exc:
        return jsonify({"erro": f"Erro ao cadastrar autor: {exc}"}), 500


@autores_bp.route("/<int:autor_id>", methods=["PUT"])
@jwt_required()
def atualizar_autor(autor_id):
    negado = _exigir_admin()
    if negado:
        return negado

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, nome, nacionalidade FROM autores WHERE id = ?", (autor_id,))
    existente = cursor.fetchone()

    if not existente:
        conn.close()
        return jsonify({"erro": "Autor nao encontrado."}), 404

    dados = request.get_json(silent=True) or {}
    nome = (
        (dados["nome"] or "").strip()
        if "nome" in dados and dados["nome"] is not None
        else existente["nome"]
    )
    nacionalidade = (
        (str(dados["nacionalidade"]).strip() or None)
        if "nacionalidade" in dados and dados["nacionalidade"] is not None
        else existente["nacionalidade"]
    )

    if not nome:
        conn.close()
        return jsonify({"erro": "O campo 'nome' nao pode ser vazio."}), 400

    try:
        cursor.execute(
            "UPDATE autores SET nome = ?, nacionalidade = ? WHERE id = ?",
            (nome, nacionalidade, autor_id),
        )
        conn.commit()
        cursor.execute(
            "SELECT id, nome, nacionalidade FROM autores WHERE id = ?", (autor_id,)
        )
        atualizado = dict(cursor.fetchone())
        conn.close()
        return jsonify(atualizado), 200
    except sqlite3.Error as exc:
        conn.close()
        return jsonify({"erro": f"Erro ao atualizar autor: {exc}"}), 500


@autores_bp.route("/<int:autor_id>", methods=["DELETE"])
@jwt_required()
def excluir_autor(autor_id):
    negado = _exigir_admin()
    if negado:
        return negado

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM autores WHERE id = ?", (autor_id,))
    existente = cursor.fetchone()

    if not existente:
        conn.close()
        return jsonify({"erro": "Autor nao encontrado."}), 404

    try:
        cursor.execute("DELETE FROM autores WHERE id = ?", (autor_id,))
        conn.commit()
        conn.close()
        return jsonify({"mensagem": "Autor excluido com sucesso."}), 200
    except sqlite3.Error as exc:
        conn.close()
        return jsonify({"erro": f"Erro ao excluir autor: {exc}"}), 500