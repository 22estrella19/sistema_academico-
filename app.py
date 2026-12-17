import os
from flask import Flask, render_template, request, redirect, url_for

app = Flask(__name__)

# Almacena los estudiantes ingresados en memoria
estudiantes = []


def evaluar_estudiante(nombre, apellido, nota_mc, nota_fc, asistencia, nota_recuperacion=None):
    promedio_ciclo = (nota_mc + nota_fc) / 2
    promedio_recuperacion = None
    necesita_recuperacion = False

    if asistencia < 75:
        estado = "Reprobado"
        mensaje = "El estudiante reprueba por faltas"
    else:
        if promedio_ciclo < 4:
            estado = "Reprobado"
            mensaje = "El estudiante reprueba por notas"
        elif promedio_ciclo >= 7:
            estado = "Aprobado"
            mensaje = "El estudiante aprueba con las notas de medio ciclo y fin de ciclo"
        else:
            necesita_recuperacion = True
            if nota_recuperacion is None:
                estado = "Recuperación"
                mensaje = "El estudiante debe dar la prueba de recuperacion"
            else:
                promedio_recuperacion = (promedio_ciclo + nota_recuperacion) / 2
                if promedio_recuperacion >= 7:
                    estado = "Aprobado"
                    mensaje = "El estudiante aprueba con el examen de recuperacion"
                else:
                    estado = "Reprobado"
                    mensaje = "El estudiante reprueba por notas con el examen de recuperacion"

    return {
        "nombre": nombre,
        "apellido": apellido,
        "nota_mc": round(nota_mc, 2),
        "nota_fc": round(nota_fc, 2),
        "asistencia": round(asistencia, 2),
        "promedio_ciclo": round(promedio_ciclo, 2),
        "nota_recuperacion": round(nota_recuperacion, 2) if nota_recuperacion is not None else "-",
        "promedio_recuperacion": round(promedio_recuperacion, 2) if promedio_recuperacion is not None else "-",
        "necesita_recuperacion": necesita_recuperacion,
        "estado": estado,
        "mensaje": mensaje,
    }


@app.route("/", methods=["GET", "POST"])
def index():
    error = None

    if request.method == "POST":
        accion = request.form.get("accion")

        if accion == "limpiar":
            estudiantes.clear()
            return redirect(url_for("index"))

        nombre = request.form.get("nombre", "").strip()
        apellido = request.form.get("apellido", "").strip()
        nota_mc_str = request.form.get("nota_mc", "").strip()
        nota_fc_str = request.form.get("nota_fc", "").strip()
        asistencia_str = request.form.get("asistencia", "").strip()
        nota_rec_str = request.form.get("nota_recuperacion", "").strip()

        try:
            nota_mc = float(nota_mc_str)
            nota_fc = float(nota_fc_str)
            asistencia = float(asistencia_str)
            nota_recuperacion = float(nota_rec_str) if nota_rec_str != "" else None

            if not (0 <= asistencia <= 100):
                error = "Puntaje inválido. La asistencia debe estar entre 0 y 100."
            elif not (0 <= nota_mc <= 10) or not (0 <= nota_fc <= 10):
                error = "Las notas de medio ciclo y fin de ciclo deben estar entre 0 y 10."
            elif nota_recuperacion is not None and not (0 <= nota_recuperacion <= 10):
                error = "La nota de recuperación debe estar entre 0 y 10."
            else:
                resultado = evaluar_estudiante(
                    nombre, apellido, nota_mc, nota_fc, asistencia, nota_recuperacion
                )
                estudiantes.append(resultado)
                return redirect(url_for("index"))
        except ValueError:
            error = "Por favor, ingresa valores numéricos válidos en las notas y la asistencia."

    total_estudiantes = len(estudiantes)
    aprobados = sum(1 for e in estudiantes if e["estado"] == "Aprobado")
    reprobados = sum(1 for e in estudiantes if e["estado"] == "Reprobado")
    en_recuperacion = sum(1 for e in estudiantes if e["estado"] == "Recuperación")

    return render_template(
        "index.html",
        estudiantes=estudiantes,
        total_estudiantes=total_estudiantes,
        aprobados=aprobados,
        reprobados=reprobados,
        en_recuperacion=en_recuperacion,
        error=error,
    )


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=False)