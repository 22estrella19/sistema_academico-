import os

from flask import Flask, jsonify, render_template, request

app = Flask(__name__)

ASISTENCIA_MINIMA = 75


def evaluar_estudiante(nota_mc, nota_fc, asistencia, nota_recuperacion=None):
    """Aplica el algoritmo a un estudiante.

    Devuelve un diccionario con:
      - estado: "aprobado", "reprobado" o "recuperacion" (falta la nota de recuperación)
      - mensaje: texto del resultado
      - promedio: promedio del ciclo (None si reprobó por faltas)
    """
    # Paso 7: reprueba por faltas
    if asistencia < ASISTENCIA_MINIMA:
        return {"estado": "reprobado", "mensaje": "El estudiante reprueba por faltas", "promedio": None}

    # Paso 8: calcular promedio del ciclo
    promedio_ciclo = (nota_mc + nota_fc) / 2

    if promedio_ciclo < 4:
        return {"estado": "reprobado", "mensaje": "El estudiante reprueba por notas", "promedio": promedio_ciclo}

    if promedio_ciclo >= 7:
        return {
            "estado": "aprobado",
            "mensaje": "El estudiante aprueba con las notas de medio ciclo y fin de ciclo",
            "promedio": promedio_ciclo,
        }

    # Promedio entre 4 y menor a 7: prueba de recuperación
    if nota_recuperacion is None:
        return {
            "estado": "recuperacion",
            "mensaje": "El estudiante debe dar la prueba de recuperacion",
            "promedio": promedio_ciclo,
        }

    promedio_recuperacion = (promedio_ciclo + nota_recuperacion) / 2
    if promedio_recuperacion >= 7:
        return {
            "estado": "aprobado",
            "mensaje": "El estudiante aprueba con el examen de recuperacion",
            "promedio": promedio_ciclo,
        }
    return {
        "estado": "reprobado",
        "mensaje": "El estudiante reprueba por notas con el examen de recuperacion",
        "promedio": promedio_ciclo,
    }


def leer_numero(datos, campo, minimo, maximo, etiqueta):
    valor = datos.get(campo)
    if valor is None or str(valor).strip() == "":
        raise ValueError(f"Ingresa {etiqueta}.")
    try:
        numero = float(str(valor).replace(",", "."))
    except ValueError:
        raise ValueError(f"{etiqueta[0].upper() + etiqueta[1:]} debe ser un número.")
    if not (minimo <= numero <= maximo):
        raise ValueError(f"{etiqueta[0].upper() + etiqueta[1:]} debe estar entre {minimo:g} y {maximo:g}.")
    return numero


@app.route("/")
def index():
    return render_template("index.html",en_recuperacion =0) 


@app.route("/api/evaluar", methods=["GET,POST"])
def api_evaluar():
    datos = request.get_json(silent=True) or {} 
    try:
        nombre = str(datos.get("nombre", "")).strip()
        apellido = str(datos.get("apellido", "")).strip()
        if not nombre or not apellido:
            raise ValueError("Ingresa el nombre y el apellido del estudiante.")

        nota_mc = leer_numero(datos, "nota_mc", 0, 10, "la nota de medio ciclo")
        nota_fc = leer_numero(datos, "nota_fc", 0, 10, "la nota de fin de ciclo")
        asistencia = leer_numero(datos, "asistencia", 0, 100, "el puntaje de asistencia")

        nota_rec = None
        crudo = datos.get("nota_recuperacion")
        if crudo is not None and str(crudo).strip() != "":
            nota_rec = leer_numero(datos, "nota_recuperacion", 0, 10, "la nota de recuperación")

        resultado = evaluar_estudiante(nota_mc, nota_fc, asistencia, nota_rec)
    except ValueError as error:
        return jsonify({"ok": False, "error": str(error)}), 400

    if resultado["estado"] == "recuperacion":
        return jsonify({
            "ok": False,
            "requiere_recuperacion": True,
            "error": "El estudiante debe dar la prueba de recuperacion. Ingresa la nota de recuperación.",
            "promedio": resultado["promedio"],
        }), 200

    return jsonify({
        "ok": True,
        "nombre": nombre,
        "apellido": apellido,
        "nota_mc": nota_mc,
        "nota_fc": nota_fc,
        "asistencia": asistencia,
        "nota_recuperacion": nota_rec,
        **resultado,
    })


if __name__ == "__main__":
    puerto = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=puerto)
