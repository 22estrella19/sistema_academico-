
import os
from flask import Flask, render_template, request, redirect, url_for, flash
import libsql

app = Flask(__name__)
app.secret_key = os.environ.get(
    "FLASK_SECRET_KEY",
    "cambia-esta-clave-en-render"
)

DATABASE_URL = os.environ.get("TURSO_DATABASE_URL")
AUTH_TOKEN = os.environ.get("TURSO_AUTH_TOKEN")


def get_connection():
    if not DATABASE_URL or not AUTH_TOKEN:
        raise RuntimeError(
            "Faltan las variables TURSO_DATABASE_URL y TURSO_AUTH_TOKEN."
        )

    return libsql.connect(
        DATABASE_URL,
        auth_token=AUTH_TOKEN
    )


def init_db():
    conn = get_connection()

    try:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS estudiantes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nombre TEXT NOT NULL,
                medio_ciclo REAL NOT NULL,
                fin_ciclo REAL NOT NULL,
                asistencia REAL NOT NULL,
                recuperacion REAL,
                promedio REAL NOT NULL,
                resultado TEXT NOT NULL,
                aprobado INTEGER NOT NULL,
                creado_en TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.commit()
    finally:
        conn.close()


def evaluar_estudiante(nombre, medio, fin, asistencia, recuperacion):

    promedio = (medio + fin) / 2

    if asistencia < 75:
        return promedio, "El estudiante reprueba por faltas", 0

    if promedio < 4:
        return promedio, "El estudiante reprueba por notas", 0

    if promedio >= 7:
        return promedio, "El estudiante aprueba con las notas de medio ciclo y fin de ciclo", 1

    if recuperacion is None:
        raise ValueError(
            "Debe ingresar la nota de recuperación cuando el promedio está entre 4 y menos de 7."
        )

    promedio_recuperacion = (promedio + recuperacion) / 2

    if promedio_recuperacion >= 7:
        return promedio_recuperacion, "El estudiante aprueba con el examen de recuperación", 1

    return promedio_recuperacion, "El estudiante reprueba por notas con examen de recuperación", 0


@app.route("/", methods=["GET", "POST"])
def index():

    try:
        init_db()

        if request.method == "POST":

            nombre = request.form.get("nombre", "").strip()

            if not nombre:
                raise ValueError(
                    "Ingrese el nombre y apellido del estudiante."
                )

            try:
                medio = float(request.form.get("medio_ciclo", ""))
                fin = float(request.form.get("fin_ciclo", ""))
                asistencia = float(request.form.get("asistencia", ""))

                rec_text = request.form.get("recuperacion", "").strip()
                recuperacion = float(rec_text) if rec_text else None

            except ValueError:
                raise ValueError(
                    "Revise las notas y la asistencia: deben ser números válidos."
                )

            if not (0 <= medio <= 10 and 0 <= fin <= 10):
                raise ValueError(
                    "Las notas de medio ciclo y fin de ciclo deben estar entre 0 y 10."
                )

            if not (0 <= asistencia <= 100):
                raise ValueError(
                    "La asistencia debe estar entre 0 y 100."
                )

            if recuperacion is not None and not (0 <= recuperacion <= 10):
                raise ValueError(
                    "La nota de recuperación debe estar entre 0 y 10."
                )

            promedio, resultado, aprobado = evaluar_estudiante(
                nombre,
                medio,
                fin,
                asistencia,
                recuperacion
            )

            conn = get_connection()

            try:
                conn.execute("""
                    INSERT INTO estudiantes
                    (nombre, medio_ciclo, fin_ciclo, asistencia,
                     recuperacion, promedio, resultado, aprobado)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    nombre,
                    medio,
                    fin,
                    asistencia,
                    recuperacion,
                    promedio,
                    resultado,
                    aprobado
                ))

                conn.commit()

            finally:
                conn.close()

            flash(
                "Estudiante guardado correctamente en Turso.",
                "success"
            )

            return redirect(url_for("index"))

        conn = get_connection()

        try:
            rows = conn.execute("""
                SELECT id, nombre, medio_ciclo, fin_ciclo,
                       asistencia, recuperacion, promedio,
                       resultado, aprobado, creado_en
                FROM estudiantes
                ORDER BY id DESC
            """).fetchall()

        finally:
            conn.close()

        estudiantes = [
            {
                "id": r[0],
                "nombre": r[1],
                "medio_ciclo": r[2],
                "fin_ciclo": r[3],
                "asistencia": r[4],
                "recuperacion": r[5],
                "promedio": r[6],
                "resultado": r[7],
                "aprobado": r[8],
                "creado_en": r[9]
            }
            for r in rows
        ]

        total = len(estudiantes)
        aprobados = sum(
            1 for e in estudiantes if e["aprobado"] == 1
        )
        reprobados = total - aprobados

        return render_template(
            "index.html",
            estudiantes=estudiantes,
            total=total,
            aprobados=aprobados,
            reprobados=reprobados
        )

    except Exception as exc:

        return render_template(
            "index.html",
            estudiantes=[],
            total=0,
            aprobados=0,
            reprobados=0,
            error=str(exc)
        ), 500


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(
        host="0.0.0.0",
        port=port,
        debug=False
    )
