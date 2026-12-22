import os
from flask import Flask, render_template, request, redirect, url_for, flash
import libsql

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "clave-sistema-academico")

DATABASE_URL = os.environ.get("TURSO_DATABASE_URL")
AUTH_TOKEN = os.environ.get("TURSO_AUTH_TOKEN")


def get_connection():
    if not DATABASE_URL or not AUTH_TOKEN:
        raise RuntimeError("Faltan las variables de conexión de Turso.")

    return libsql.connect(
        database=DATABASE_URL,
        auth_token=AUTH_TOKEN
    )


def initialize_database():
    conn = get_connection()

    try:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS estudiantes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nombre TEXT NOT NULL,
                apellido TEXT NOT NULL,
                nota_mc REAL NOT NULL,
                nota_fc REAL NOT NULL,
                asistencia REAL NOT NULL,
                promedio_ciclo REAL NOT NULL,
                nota_recuperacion REAL,
                promedio_recuperacion REAL,
                estado TEXT NOT NULL
            )
        """)
        conn.commit()
    finally:
        conn.close()


def obtener_estudiantes():
    conn = get_connection()

    try:
        resultado = conn.execute("""
            SELECT * FROM estudiantes ORDER BY id DESC
        """)

        columnas = [
            "id", "nombre", "apellido", "nota_mc",
            "nota_fc", "asistencia", "promedio_ciclo",
            "nota_recuperacion", "promedio_recuperacion",
            "estado"
        ]

        return [
            dict(zip(columnas, fila))
            for fila in resultado.fetchall()
        ]

    finally:
        conn.close()


def guardar_estudiante(datos):
    conn = get_connection()

    try:
        conn.execute("""
            INSERT INTO estudiantes (
                nombre, apellido, nota_mc, nota_fc,
                asistencia, promedio_ciclo,
                nota_recuperacion, promedio_recuperacion,
                estado
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            datos["nombre"],
            datos["apellido"],
            datos["nota_mc"],
            datos["nota_fc"],
            datos["asistencia"],
            datos["promedio_ciclo"],
            datos["nota_recuperacion"],
            datos["promedio_recuperacion"],
            datos["estado"]
        ))

        conn.commit()

    finally:
        conn.close()


@app.route("/")
def index():
    try:
        initialize_database()
        estudiantes = obtener_estudiantes()

        aprobados = sum(
            1 for e in estudiantes
            if e["estado"].startswith("Aprobado")
        )

        reprobados = sum(
            1 for e in estudiantes
            if e["estado"].startswith("Reprobado")
        )

        return render_template(
            "index.html",
            estudiantes=estudiantes,
            total=len(estudiantes),
            aprobados=aprobados,
            reprobados=reprobados
        )

    except Exception as error:
        return render_template(
            "index.html",
            estudiantes=[],
            total=0,
            aprobados=0,
            reprobados=0,
            error=str(error)
        )


@app.route("/agregar", methods=["POST"])
def agregar():

    try:
        nombre = request.form.get("nombre", "").strip()
        apellido = request.form.get("apellido", "").strip()

        nota_mc = float(request.form.get("nota_mc", ""))
        nota_fc = float(request.form.get("nota_fc", ""))
        asistencia = float(request.form.get("asistencia", ""))

        if not nombre or not apellido:
            raise ValueError("Ingresa el nombre y apellido.")

        if not (0 <= nota_mc <= 10 and 0 <= nota_fc <= 10):
            raise ValueError("Las notas deben estar entre 0 y 10.")

        if not 0 <= asistencia <= 100:
            raise ValueError("La asistencia debe estar entre 0 y 100.")

        promedio_ciclo = (nota_mc + nota_fc) / 2

        nota_recuperacion = None
        promedio_recuperacion = None

        if asistencia < 75:
            estado = "Reprobado por faltas"

        elif promedio_ciclo < 4:
            estado = "Reprobado por notas"

        elif promedio_ciclo >= 7:
            estado = "Aprobado"

        else:
            valor_rec = request.form.get(
                "nota_recuperacion", ""
            ).strip()

            if valor_rec == "":
                raise ValueError(
                    "Debes ingresar la nota de recuperación."
                )

            nota_recuperacion = float(valor_rec)

            if not 0 <= nota_recuperacion <= 10:
                raise ValueError(
                    "La recuperación debe estar entre 0 y 10."
                )

            promedio_recuperacion = (
                promedio_ciclo + nota_recuperacion
            ) / 2

            if promedio_recuperacion >= 7:
                estado = "Aprobado con recuperación"
            else:
                estado = "Reprobado con recuperación"

        datos = {
            "nombre": nombre,
            "apellido": apellido,
            "nota_mc": nota_mc,
            "nota_fc": nota_fc,
            "asistencia": asistencia,
            "promedio_ciclo": promedio_ciclo,
            "nota_recuperacion": nota_recuperacion,
            "promedio_recuperacion": promedio_recuperacion,
            "estado": estado
        }

        guardar_estudiante(datos)

        flash(
            "Estudiante guardado correctamente.",
            "success"
        )

    except ValueError as error:
        flash(str(error), "error")

    except Exception as error:
        flash(
            f"Error al guardar: {error}",
            "error"
        )

    return redirect(url_for("index"))


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
