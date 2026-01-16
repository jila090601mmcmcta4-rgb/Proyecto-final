from flask import Flask, render_template, request, redirect, url_for, flash
from flask_login import (
    LoginManager, UserMixin,
    login_user, login_required,
    logout_user, current_user
)
import sqlite3

app = Flask(__name__)
app.secret_key = "ecorecicla_final"

# ---------- LOGIN ----------
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = "login"

# ---------- BD ----------
def db():
    return sqlite3.connect("ecorecicla.db")

def crear_tablas():
    con = db()
    cur = con.cursor()

    cur.execute("""
    CREATE TABLE IF NOT EXISTS usuarios (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        correo TEXT UNIQUE,
        contraseña TEXT,
        nombre TEXT,
        rol TEXT,
        ocupacion TEXT
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS acciones (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        material TEXT,
        kilos REAL,
        usuario_id INTEGER
    )
    """)

    con.commit()
    con.close()

crear_tablas()

# ---------- USUARIO ----------
class Usuario(UserMixin):
    def __init__(self, id, correo, nombre, rol, ocupacion):
        self.id = id
        self.correo = correo
        self.nombre = nombre
        self.rol = rol
        self.ocupacion = ocupacion

@login_manager.user_loader
def load_user(user_id):
    con = db()
    cur = con.cursor()
    cur.execute(
        "SELECT id, correo, nombre, rol, ocupacion FROM usuarios WHERE id=?",
        (user_id,)
    )
    u = cur.fetchone()
    con.close()
    return Usuario(*u) if u else None

# ---------- REGISTRO ----------
@app.route("/", methods=["GET", "POST"])
def registro():
    mensaje = ""
    if request.method == "POST":
        correo = request.form["correo"]
        contraseña = request.form["contraseña"]

        try:
            con = db()
            cur = con.cursor()
            cur.execute(
                "INSERT INTO usuarios (correo, contraseña) VALUES (?,?)",
                (correo, contraseña)
            )
            con.commit()
            user_id = cur.lastrowid
            con.close()

            login_user(load_user(user_id))
            return redirect(url_for("perfil"))
        except:
            mensaje = "Ese correo ya está registrado ❌"

    return render_template("registro.html", mensaje=mensaje)

# ---------- LOGIN ----------
@app.route("/login", methods=["GET", "POST"])
def login():
    mensaje = ""
    if request.method == "POST":
        correo = request.form["correo"]
        contraseña = request.form["contraseña"]

        con = db()
        cur = con.cursor()
        cur.execute("""
            SELECT id, correo, nombre, rol, ocupacion
            FROM usuarios
            WHERE correo=? AND contraseña=?
        """, (correo, contraseña))
        u = cur.fetchone()
        con.close()

        if u:
            login_user(Usuario(*u))
            return redirect(url_for("acciones"))
        else:
            mensaje = "Datos incorrectos ❌"

    return render_template("login.html", mensaje=mensaje)

# ---------- PERFIL ----------
@app.route("/perfil", methods=["GET", "POST"])
@login_required
def perfil():
    if request.method == "POST":
        nombre = request.form["nombre"]
        rol = request.form["rol"]
        ocupacion = request.form["ocupacion"]

        con = db()
        cur = con.cursor()
        cur.execute("""
            UPDATE usuarios
            SET nombre=?, rol=?, ocupacion=?
            WHERE id=?
        """, (nombre, rol, ocupacion, current_user.id))
        con.commit()
        con.close()

        return redirect(url_for("acciones"))

    return render_template("perfil.html")

# ---------- ACCIONES ----------
@app.route("/acciones", methods=["GET", "POST"])
@login_required
def acciones():
    con = db()
    cur = con.cursor()

    if request.method == "POST":
        material = request.form["material"]
        kilos = request.form["kilos"]

        cur.execute(
            "INSERT INTO acciones (material, kilos, usuario_id) VALUES (?,?,?)",
            (material, kilos, current_user.id)
        )
        con.commit()

    cur.execute("""
        SELECT id, material, kilos
        FROM acciones
        WHERE usuario_id=?
    """, (current_user.id,))
    acciones = cur.fetchall()
    con.close()

    return render_template("acciones.html", acciones=acciones, usuario=current_user)

# ---------- EDITAR ACCIÓN ----------
@app.route("/editar_accion/<int:id>", methods=["GET", "POST"])
@login_required
def editar_accion(id):
    con = db()
    cur = con.cursor()

    if request.method == "POST":
        material = request.form["material"]
        kilos = request.form["kilos"]

        cur.execute("""
            UPDATE acciones
            SET material=?, kilos=?
            WHERE id=? AND usuario_id=?
        """, (material, kilos, id, current_user.id))
        con.commit()
        con.close()
        return redirect(url_for("acciones"))

    cur.execute("""
        SELECT id, material, kilos
        FROM acciones
        WHERE id=? AND usuario_id=?
    """, (id, current_user.id))
    accion = cur.fetchone()
    con.close()

    return render_template("editar_accion.html", accion=accion)

# ---------- ELIMINAR ACCIÓN ----------
@app.route("/eliminar_accion/<int:id>")
@login_required
def eliminar_accion(id):
    con = db()
    cur = con.cursor()
    cur.execute(
        "DELETE FROM acciones WHERE id=? AND usuario_id=?",
        (id, current_user.id)
    )
    con.commit()
    con.close()
    return redirect(url_for("acciones"))

# ---------- LOGOUT ----------
@app.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("login"))

if __name__ == "__main__":
    app.run(debug=True)
