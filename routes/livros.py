from flask import Blueprint, request, jsonify
from flask_jwt_extended import jwt_required, get_jwt
import sqlite3
from database import get_connection

# Autor: Gabriel Rios da Silva Dias
livros_bp = Blueprint("livros", __name__, url_prefix="/livros")


def _exigir_admin():
    claims = get_jwt()
    if claims.get("perfil") != "administrador":
        return jsonify(
            {"erro": "Acesso negado. Apenas administradores podem realizar esta acao."}
        ), 403
    return None


@livros_bp.route("", methods=["GET"])
def listar_livros():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT
            l.id,
            l.titulo,
            l.ano,
            l.autor_id,
            a.nome AS autor_nome,
            a.nacionalidade AS autor_nacionalidade
        FROM livros l
        INNER JOIN autores a ON l.autor_id = a.id
        ORDER BY l.id ASC
    """)
    livros = [dict(row) for row in cursor.fetchall()]
    conn.close()
    return jsonify(livros), 200


@livros_bp.route("/<int:livro_id>", methods=["GET"])
def consultar_livro(livro_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        """
        SELECT
            l.id,
            l.titulo,
            l.ano,
            l.autor_id,
            a.nome AS autor_nome,
            a.nacionalidade AS autor_nacionalidade
        FROM livros l
        INNER JOIN autores a ON l.autor_id = a.id
        WHERE l.id = ?
        """,
        (livro_id,),
    )
    livro = cursor.fetchone()
    conn.close()

    if not livro:
        return jsonify({"erro": "Livro nao encontrado."}), 404

    return jsonify(dict(livro)), 200


@livros_bp.route("", methods=["POST"])
@jwt_required()
def cadastrar_livro():
    negado = _exigir_admin()
    if negado:
        return negado

    dados = request.get_json(silent=True) or {}
    titulo = (dados.get("titulo") or "").strip()
    ano = dados.get("ano")
    autor_id = dados.get("autor_id")

    if not titulo or autor_id is None:
        return jsonify(
            {"erro": "Os campos 'titulo' e 'autor_id' sao obrigatorios."}
        ), 400

    if ano is not None:
        try:
            ano = int(ano)
        except (ValueError, TypeError):
            return jsonify({"erro": "O campo 'ano' deve ser um numero inteiro."}), 400

    try:
        autor_id = int(autor_id)
    except (ValueError, TypeError):
        return jsonify({"erro": "O campo 'autor_id' deve ser um numero inteiro."}), 400

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM autores WHERE id = ?", (autor_id,))
    autor = cursor.fetchone()

    if not autor:
        conn.close()
        return jsonify(
            {"erro": "Autor informado nao existe. Cadastre o autor antes do livro."}
        ), 400

    try:
        cursor.execute(
            "INSERT INTO livros (titulo, ano, autor_id) VALUES (?, ?, ?)",
            (titulo, ano, autor_id),
        )
        conn.commit()
        novo_id = cursor.lastrowid
        cursor.execute(
            """
            SELECT
                l.id,
                l.titulo,
                l.ano,
                l.autor_id,
                a.nome AS autor_nome,
                a.nacionalidade AS autor_nacionalidade
            FROM livros l
            INNER JOIN autores a ON l.autor_id = a.id
            WHERE l.id = ?
            """,
            (novo_id,),
        )
        livro = dict(cursor.fetchone())
        conn.close()
        return jsonify(livro), 201
    except sqlite3.Error as exc:
        conn.close()
        return jsonify({"erro": f"Erro ao cadastrar livro: {exc}"}), 500


@livros_bp.route("/<int:livro_id>", methods=["PUT"])
@jwt_required()
def atualizar_livro(livro_id):
    negado = _exigir_admin()
    if negado:
        return negado

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, titulo, ano, autor_id FROM livros WHERE id = ?", (livro_id,)
    )
    existente = cursor.fetchone()

    if not existente:
        conn.close()
        return jsonify({"erro": "Livro nao encontrado."}), 404

    dados = request.get_json(silent=True) or {}
    titulo = (
        (dados["titulo"] or "").strip()
        if "titulo" in dados and dados["titulo"] is not None
        else existente["titulo"]
    )
    ano = dados["ano"] if "ano" in dados else existente["ano"]
    autor_id = dados["autor_id"] if "autor_id" in dados else existente["autor_id"]

    if not titulo:
        conn.close()
        return jsonify({"erro": "O campo 'titulo' nao pode ser vazio."}), 400

    if ano is not None:
        try:
            ano = int(ano)
        except (ValueError, TypeError):
            conn.close()
            return jsonify({"erro": "O campo 'ano' deve ser um numero inteiro."}), 400

    try:
        autor_id = int(autor_id)
    except (ValueError, TypeError):
        conn.close()
        return jsonify({"erro": "O campo 'autor_id' deve ser um numero inteiro."}), 400

    cursor.execute("SELECT id FROM autores WHERE id = ?", (autor_id,))
    if not cursor.fetchone():
        conn.close()
        return jsonify({"erro": "Autor informado nao existe."}), 400

    try:
        cursor.execute(
            "UPDATE livros SET titulo = ?, ano = ?, autor_id = ? WHERE id = ?",
            (titulo, ano, autor_id, livro_id),
        )
        conn.commit()
        cursor.execute(
            """
            SELECT
                l.id,
                l.titulo,
                l.ano,
                l.autor_id,
                a.nome AS autor_nome,
                a.nacionalidade AS autor_nacionalidade
            FROM livros l
            INNER JOIN autores a ON l.autor_id = a.id
            WHERE l.id = ?
            """,
            (livro_id,),
        )
        atualizado = dict(cursor.fetchone())
        conn.close()
        return jsonify(atualizado), 200
    except sqlite3.Error as exc:
        conn.close()
        return jsonify({"erro": f"Erro ao atualizar livro: {exc}"}), 500


@livros_bp.route("/<int:livro_id>", methods=["DELETE"])
@jwt_required()
def excluir_livro(livro_id):
    negado = _exigir_admin()
    if negado:
        return negado

    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM livros WHERE id = ?", (livro_id,))
    existente = cursor.fetchone()

    if not existente:
        conn.close()
        return jsonify({"erro": "Livro nao encontrado."}), 404

    try:
        cursor.execute("DELETE FROM livros WHERE id = ?", (livro_id,))
        conn.commit()
        conn.close()
        return jsonify({"mensagem": "Livro excluido com sucesso."}), 200
    except sqlite3.Error as exc:
        conn.close()
        return jsonify({"erro": f"Erro ao excluir livro: {exc}"}), 500