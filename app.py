from flask import Flask, render_template, request, jsonify

app = Flask(__name__)

estudiantes = []


@app.route("/")
def inicio():
    return render_template("index.html")


@app.route("/agregar", methods=["POST"])
def agregar():
    datos = request.get_json()

    nombre = datos.get("nombre", "").strip()
    apellido = datos.get("apellido", "").strip()

    try:
        promedio = float(datos.get("promedio"))
        asistencia = float(datos.get("asistencia"))
    except (ValueError, TypeError):
        return jsonify({"error": "Ingrese valores numéricos válidos"}), 400

    if not nombre or not apellido:
        return jsonify({"error": "Ingrese nombre y apellido"}), 400

    if not 0 <= promedio <= 10 or not 0 <= asistencia <= 100:
        return jsonify({"error": "Revise el promedio y la asistencia"}), 400

    if asistencia < 75 or promedio < 4:
        estado = "Reprobado"
    elif promedio < 7:
        estado = "Recuperación"
    else:
        estado = "Aprobado"

    estudiante = {
        "numero": len(estudiantes) + 1,
        "nombre": nombre,
        "apellido": apellido,
        "promedio": promedio,
        "asistencia": asistencia,
        "estado": estado
    }

    estudiantes.append(estudiante)

    return jsonify({
        "mensaje": "Estudiante agregado correctamente",
        "estudiante": estudiante
    })


@app.route("/finalizar", methods=["GET"])
def finalizar():
    return jsonify({
        "total": len(estudiantes),
        "aprobados": sum(e["estado"] == "Aprobado" for e in estudiantes),
        "reprobados": sum(e["estado"] == "Reprobado" for e in estudiantes),
        "recuperacion": sum(e["estado"] == "Recuperación" for e in estudiantes),
        "estudiantes": estudiantes
    })


if __name__ == "__main__":
    app.run()
