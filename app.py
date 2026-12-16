from flask import Flask, abort, render_template, redirect, url_for, request, flash, session
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
import os
from dotenv import load_dotenv

load_dotenv()

# Inicialización de la aplicación
app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY')
app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get(
    'DATABASE_URL', 'sqlite:///veterinaria.db'
)
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['DEMO_LOGIN_ENABLED'] = os.environ.get(
    'DEMO_LOGIN_ENABLED', 'false'
).lower() in ('1', 'true', 'yes')

# Inicialización de la base de datos
db = SQLAlchemy(app)

# Configuración del sistema de Login
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

@app.context_processor
def inject_demo_login_config():
    return {'demo_login_enabled': app.config['DEMO_LOGIN_ENABLED']}

@app.before_request
def protect_demo_session():
    if (
        session.get('demo_read_only')
        and request.method in ('POST', 'PUT', 'PATCH', 'DELETE')
        and request.endpoint != 'login'
    ):
        abort(403, description='La sesión de demostración es de solo lectura.')

# Modelos de la Base de Datos
class Usuario(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(100), unique=True)
    password = db.Column(db.String(100))
    nombre = db.Column(db.String(100))
    apellido = db.Column(db.String(100))
    rol = db.Column(db.String(20), default='cliente')  # cliente, veterinario, admin
    fecha_registro = db.Column(db.DateTime, default=datetime.utcnow)

class Paciente(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(100))
    especie = db.Column(db.String(50))
    raza = db.Column(db.String(100))
    fecha_nacimiento = db.Column(db.Date)
    genero = db.Column(db.String(10))
    color = db.Column(db.String(50))
    peso = db.Column(db.Float)
    propietario_id = db.Column(db.Integer, db.ForeignKey('usuario.id'))
    propietario = db.relationship('Usuario', backref=db.backref('pacientes', lazy=True))
    fecha_registro = db.Column(db.DateTime, default=datetime.utcnow)
    activo = db.Column(db.Boolean, default=True)

class Cita(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    fecha_hora = db.Column(db.DateTime, nullable=False)
    motivo = db.Column(db.String(200))
    estado = db.Column(db.String(20), default='pendiente')  # pendiente, confirmada, completada, cancelada
    paciente_id = db.Column(db.Integer, db.ForeignKey('paciente.id'), nullable=False)
    paciente = db.relationship('Paciente', backref=db.backref('citas', lazy=True))
    veterinario_id = db.Column(db.Integer, db.ForeignKey('usuario.id'))
    veterinario = db.relationship('Usuario')
    servicio_id = db.Column(db.Integer, db.ForeignKey('servicio.id'))
    servicio = db.relationship('Servicio')
    notas = db.Column(db.Text)
    fecha_creacion = db.Column(db.DateTime, default=datetime.utcnow)

class Servicio(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(100), nullable=False)
    descripcion = db.Column(db.Text)
    precio = db.Column(db.Float, nullable=False)
    duracion_minutos = db.Column(db.Integer)
    disponible = db.Column(db.Boolean, default=True)

class HistorialClinico(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    fecha = db.Column(db.DateTime, default=datetime.utcnow)
    paciente_id = db.Column(db.Integer, db.ForeignKey('paciente.id'), nullable=False)
    paciente = db.relationship('Paciente', backref=db.backref('historial', lazy=True))
    veterinario_id = db.Column(db.Integer, db.ForeignKey('usuario.id'))
    veterinario = db.relationship('Usuario')
    diagnostico = db.Column(db.Text)
    tratamiento = db.Column(db.Text)
    observaciones = db.Column(db.Text)
    cita_id = db.Column(db.Integer, db.ForeignKey('cita.id'))
    cita = db.relationship('Cita', backref=db.backref('historial', lazy=True))

class Producto(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(100), nullable=False)
    descripcion = db.Column(db.Text)
    categoria = db.Column(db.String(50))  # medicamento, alimento, accesorio, etc.
    precio = db.Column(db.Float, nullable=False)
    stock = db.Column(db.Integer, default=0)
    disponible = db.Column(db.Boolean, default=True)

class Venta(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    fecha = db.Column(db.DateTime, default=datetime.utcnow)
    usuario_id = db.Column(db.Integer, db.ForeignKey('usuario.id'))
    usuario = db.relationship('Usuario')
    total = db.Column(db.Float, nullable=False)
    estado = db.Column(db.String(20), default='completada')  # pendiente, completada, cancelada

class DetalleVenta(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    venta_id = db.Column(db.Integer, db.ForeignKey('venta.id'), nullable=False)
    venta = db.relationship('Venta', backref=db.backref('detalles', lazy=True))
    producto_id = db.Column(db.Integer, db.ForeignKey('producto.id'))
    producto = db.relationship('Producto')
    servicio_id = db.Column(db.Integer, db.ForeignKey('servicio.id'))
    servicio = db.relationship('Servicio')
    cantidad = db.Column(db.Integer, default=1)
    precio_unitario = db.Column(db.Float, nullable=False)
    subtotal = db.Column(db.Float, nullable=False)

class Factura(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    numero = db.Column(db.String(20), unique=True)
    fecha = db.Column(db.DateTime, default=datetime.utcnow)
    venta_id = db.Column(db.Integer, db.ForeignKey('venta.id'), nullable=False)
    venta = db.relationship('Venta', backref=db.backref('factura', uselist=False))
    cliente_id = db.Column(db.Integer, db.ForeignKey('usuario.id'))
    cliente = db.relationship('Usuario')
    total = db.Column(db.Float, nullable=False)
    estado = db.Column(db.String(20), default='emitida')  # emitida, anulada

# Crear las tablas en la base de datos
with app.app_context():
    db.create_all()

# Callback para cargar un usuario desde la base de datos
@login_manager.user_loader
def load_user(user_id):
    return Usuario.query.get(int(user_id))

# Rutas de autenticación
@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated and not session.get('demo_read_only'):
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        remember = True if request.form.get('remember') else False
        
        user = Usuario.query.filter_by(email=email).first()
        
        # Verificar si el usuario existe y la contraseña es correcta
        if not user or not check_password_hash(user.password, password):
            flash('Por favor verifica tus credenciales e intenta nuevamente.')
            return redirect(url_for('login'))
        
        # Si las credenciales son correctas, iniciar sesión
        session.pop('demo_read_only', None)
        login_user(user, remember=remember)
        return redirect(url_for('dashboard'))
    
    return render_template('auth/login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    
    if request.method == 'POST':
        email = request.form.get('email')
        nombre = request.form.get('nombre')
        apellido = request.form.get('apellido')
        password = request.form.get('password')
        
        # Verificar si el usuario ya existe
        user = Usuario.query.filter_by(email=email).first()
        
        if user:
            flash('El correo electrónico ya está registrado.')
            return redirect(url_for('register'))
        
        # Crear nuevo usuario
        nuevo_usuario = Usuario(
            email=email,
            nombre=nombre,
            apellido=apellido,
            password=generate_password_hash(password, method='pbkdf2:sha256')
        )
        
        # Agregar a la base de datos
        db.session.add(nuevo_usuario)
        db.session.commit()
        
        flash('¡Registro exitoso! Ahora puedes iniciar sesión.')
        return redirect(url_for('login'))
    
    return render_template('auth/register.html')

@app.route('/logout')
@login_required
def logout():
    session.pop('demo_read_only', None)
    logout_user()
    return redirect(url_for('index'))

@app.route('/demo-login')
def demo_login():
    if not app.config['DEMO_LOGIN_ENABLED']:
        abort(404)

    demo_admin = Usuario.query.filter_by(email='admin@veterinaria.com').first()
    if not demo_admin:
        demo_admin = Usuario(
            email='admin@veterinaria.com',
            password=generate_password_hash(os.getenv('DEMO_ADMIN_PASSWORD', 'BioVetDemo2026!')),
            nombre='Administrador',
            apellido='Demo',
            rol='admin'
        )
        db.session.add(demo_admin)
    else:
        demo_admin.rol = 'admin'
    db.session.commit()

    login_user(demo_admin, remember=False, fresh=True)
    session['demo_read_only'] = True
    flash('Estás en una sesión demo de solo lectura.')
    return redirect(url_for('admin_dashboard'))


# Rutas principales
@app.route('/')
def index():
    servicios = Servicio.query.filter_by(disponible=True).limit(6).all()
    return render_template('index.html', servicios=servicios)

@app.route('/dashboard')
@login_required
def dashboard():
    if current_user.rol == 'admin':
        return redirect(url_for('admin_dashboard'))
    elif current_user.rol == 'veterinario':
        return redirect(url_for('vet_dashboard'))
    else:
        # Dashboard para clientes
        pacientes = Paciente.query.filter_by(propietario_id=current_user.id).all()
        citas_pendientes = Cita.query.join(Paciente).filter(
            Paciente.propietario_id == current_user.id,
            Cita.estado.in_(['pendiente', 'confirmada'])
        ).order_by(Cita.fecha_hora).all()
        
        return render_template('dashboard/index.html', 
                              pacientes=pacientes, 
                              citas_pendientes=citas_pendientes)

@app.route('/admin')
@login_required
def admin_dashboard():
    if current_user.rol != 'admin':
        flash('No tienes permiso para acceder a esta área.')
        return redirect(url_for('dashboard'))
    
    usuarios = Usuario.query.count()
    pacientes = Paciente.query.count()
    citas_hoy = Cita.query.filter(
        Cita.fecha_hora >= datetime.today().replace(hour=0, minute=0, second=0),
        Cita.fecha_hora <= datetime.today().replace(hour=23, minute=59, second=59)
    ).count()
    
    return render_template('dashboard/admin.html', 
                          usuarios=usuarios, 
                          pacientes=pacientes, 
                          citas_hoy=citas_hoy)

@app.route('/admin/usuarios')
@login_required
def lista_usuarios():
    if current_user.rol != 'admin':
        flash('No tienes permiso para acceder a esta área.')
        return redirect(url_for('dashboard'))

    usuarios = Usuario.query.order_by(
        Usuario.fecha_registro.desc(), Usuario.id.desc()
    ).all()
    return render_template('dashboard/usuarios.html', usuarios=usuarios)

@app.route('/vet-dashboard')
@login_required
def vet_dashboard():
    if current_user.rol != 'veterinario':
        flash('No tienes permiso para acceder a esta área.')
        return redirect(url_for('dashboard'))
    
    # Citas del día para este veterinario
    citas_hoy = Cita.query.filter(
        Cita.veterinario_id == current_user.id,
        Cita.fecha_hora >= datetime.today().replace(hour=0, minute=0, second=0),
        Cita.fecha_hora <= datetime.today().replace(hour=23, minute=59, second=59)
    ).order_by(Cita.fecha_hora).all()
    
    return render_template('dashboard/index.html', citas_hoy=citas_hoy)

@app.route('/profile')
@login_required
def profile():
    return render_template('dashboard/profile.html', user=current_user)

# Rutas para Pacientes
@app.route('/pacientes')
@login_required
def lista_pacientes():
    if current_user.rol == 'cliente':
        # Si es cliente, solo ve sus mascotas
        pacientes = Paciente.query.filter_by(propietario_id=current_user.id).all()
    else:
        # Si es veterinario o admin, ve todos los pacientes
        pacientes = Paciente.query.all()
    
    return render_template('pacientes/lista.html', pacientes=pacientes)

@app.route('/pacientes/nuevo', methods=['GET', 'POST'])
@login_required
def nuevo_paciente():
    if request.method == 'POST':
        # Si es veterinario o admin, puede asignar a cualquier propietario
        if current_user.rol in ['veterinario', 'admin'] and request.form.get('propietario_id'):
            propietario_id = request.form.get('propietario_id')
        else:
            # Si es cliente, el propietario es el usuario actual
            propietario_id = current_user.id
        
        nuevo_paciente = Paciente(
            nombre=request.form.get('nombre'),
            especie=request.form.get('especie'),
            raza=request.form.get('raza'),
            fecha_nacimiento=datetime.strptime(request.form.get('fecha_nacimiento'), '%Y-%m-%d'),
            genero=request.form.get('genero'),
            color=request.form.get('color'),
            peso=float(request.form.get('peso')),
            propietario_id=propietario_id
        )
        
        db.session.add(nuevo_paciente)
        db.session.commit()
        
        flash('Paciente registrado exitosamente.')
        return redirect(url_for('lista_pacientes'))
    
    # Para el formulario, si es veterinario o admin, mostrar lista de propietarios
    propietarios = None
    if current_user.rol in ['veterinario', 'admin']:
        propietarios = Usuario.query.filter_by(rol='cliente').all()
    
    return render_template('pacientes/registro.html', propietarios=propietarios)

@app.route('/pacientes/<int:id>')
@login_required
def detalle_paciente(id):
    paciente = Paciente.query.get_or_404(id)
    
    # Verificar permisos
    if current_user.rol == 'cliente' and paciente.propietario_id != current_user.id:
        flash('No tienes permiso para ver este paciente.')
        return redirect(url_for('lista_pacientes'))
    
    historial = HistorialClinico.query.filter_by(paciente_id=id).order_by(HistorialClinico.fecha.desc()).all()
    citas = Cita.query.filter_by(paciente_id=id).order_by(Cita.fecha_hora.desc()).all()
    
    return render_template('pacientes/detalle.html', 
                          paciente=paciente, 
                          historial=historial, 
                          citas=citas)

# Rutas para Citas
@app.route('/citas')
@login_required
def lista_citas():
    if current_user.rol == 'cliente':
        # Si es cliente, solo ve sus citas
        citas = Cita.query.join(Paciente).filter(Paciente.propietario_id == current_user.id).all()
    elif current_user.rol == 'veterinario':
        # Si es veterinario, ve sus citas asignadas
        citas = Cita.query.filter_by(veterinario_id=current_user.id).all()
    else:
        # Si es admin, ve todas las citas
        citas = Cita.query.all()
    
    return render_template('citas/calendario.html', citas=citas)

@app.route('/citas/nueva', methods=['GET', 'POST'])
@login_required
def nueva_cita():
    if request.method == 'POST':
        paciente_id = request.form.get('paciente_id')
        fecha = request.form.get('fecha')
        hora = request.form.get('hora')
        motivo = request.form.get('motivo')
        servicio_id = request.form.get('servicio_id')
        
        # Combinar fecha y hora
        fecha_hora = datetime.strptime(f"{fecha} {hora}", '%Y-%m-%d %H:%M')
        
        # Crear nueva cita
        nueva_cita = Cita(
            paciente_id=paciente_id,
            fecha_hora=fecha_hora,
            motivo=motivo,
            servicio_id=servicio_id
        )
        
        db.session.add(nueva_cita)
        db.session.commit()
        
        flash('Cita agendada exitosamente.')
        return redirect(url_for('lista_citas'))
    
    # Obtener pacientes según el rol
    if current_user.rol == 'cliente':
        pacientes = Paciente.query.filter_by(propietario_id=current_user.id).all()
    else:
        pacientes = Paciente.query.all()
    
    servicios = Servicio.query.filter_by(disponible=True).all()
    
    return render_template('citas/nueva.html', 
                          pacientes=pacientes, 
                          servicios=servicios)

@app.route('/citas/<int:id>')
@login_required
def detalle_cita(id):
    cita = Cita.query.get_or_404(id)
    
    # Verificar permisos
    if current_user.rol == 'cliente' and cita.paciente.propietario_id != current_user.id:
        flash('No tienes permiso para ver esta cita.')
        return redirect(url_for('lista_citas'))
    
    return render_template('citas/detalle.html', cita=cita)
#rutas para citas adicional 
@app.route('/citas/<int:id>/estado', methods=['POST'])
@login_required
def cambiar_estado_cita(id):
    # Solo veterinarios y admin pueden cambiar el estado
    if current_user.rol not in ['veterinario', 'admin']:
        flash('No tienes permiso para realizar esta acción.')
        return redirect(url_for('lista_citas'))
    
    cita = Cita.query.get_or_404(id)
    nuevo_estado = request.form.get('estado')
    
    # Validar que el estado sea válido
    estados_validos = ['pendiente', 'confirmada', 'completada', 'cancelada']
    if nuevo_estado not in estados_validos:
        flash('Estado no válido.')
        return redirect(url_for('lista_citas'))
    
    # Actualizar el estado
    cita.estado = nuevo_estado
    db.session.commit()
    
    flash(f'Cita {nuevo_estado} exitosamente.')
    return redirect(url_for('lista_citas'))


# Rutas para Historial Clínico
@app.route('/historial/<int:paciente_id>')
@login_required
def historial_paciente(paciente_id):
    paciente = Paciente.query.get_or_404(paciente_id)
    
    # Verificar permisos
    if current_user.rol == 'cliente' and paciente.propietario_id != current_user.id:
        flash('No tienes permiso para ver este historial.')
        return redirect(url_for('lista_pacientes'))
    
    historial = HistorialClinico.query.filter_by(paciente_id=paciente_id).order_by(HistorialClinico.fecha.desc()).all()
    
    return render_template('historial/lista.html', 
                          paciente=paciente, 
                          historial=historial)

@app.route('/historial/nuevo/<int:paciente_id>', methods=['GET', 'POST'])
@login_required
def nuevo_historial(paciente_id):
    # Solo veterinarios pueden agregar al historial
    if current_user.rol != 'veterinario' and current_user.rol != 'admin':
        flash('No tienes permiso para agregar entradas al historial clínico.')
        return redirect(url_for('historial_paciente', paciente_id=paciente_id))
    
    paciente = Paciente.query.get_or_404(paciente_id)
    
    if request.method == 'POST':
        diagnostico = request.form.get('diagnostico')
        tratamiento = request.form.get('tratamiento')
        observaciones = request.form.get('observaciones')
        cita_id = request.form.get('cita_id')
        
        nuevo_registro = HistorialClinico(
            paciente_id=paciente_id,
            veterinario_id=current_user.id,
            diagnostico=diagnostico,
            tratamiento=tratamiento,
            observaciones=observaciones,
            cita_id=cita_id if cita_id else None
        )
        
        db.session.add(nuevo_registro)
        db.session.commit()
        
        flash('Registro añadido al historial clínico.')
        return redirect(url_for('historial_paciente', paciente_id=paciente_id))
    
    # Obtener citas recientes del paciente para vincular
    citas = Cita.query.filter_by(
        paciente_id=paciente_id,
        estado='completada'
    ).order_by(Cita.fecha_hora.desc()).limit(5).all()
    
    return render_template('historial/nuevo.html', 
                          paciente=paciente, 
                          citas=citas)

@app.route('/historial/detalle/<int:id>')
@login_required
def detalle_historial(id):
    registro = HistorialClinico.query.get_or_404(id)
    
    # Verificar permisos
    if current_user.rol == 'cliente' and registro.paciente.propietario_id != current_user.id:
        flash('No tienes permiso para ver este registro.')
        return redirect(url_for('lista_pacientes'))
    
    return render_template('historial/detalle.html', registro=registro)

# Rutas para Servicios
@app.route('/servicios')
def lista_servicios():
    servicios = Servicio.query.filter_by(disponible=True).all()
    return render_template('servicios/lista.html', servicios=servicios)

@app.route('/servicios/<string:servicio>')
def detalle_servicio(servicio):
    # Mapeo de URL a servicios
    servicios_map = {
        'consulta': 'consulta.html',
        'cirugia': 'cirugia.html',
        'laboratorio': 'laboratorio.html',
        'vacunacion': 'vacunacion.html',
        'peluqueria': 'peluqueria.html',
        'hospitalizacion': 'hospitalizacion.html',
        'odontologia': 'odontologia.html',
        'emergencias': 'emergencias.html'
    }
    
    if servicio not in servicios_map:
        return redirect(url_for('lista_servicios'))
    
    return render_template(f'servicios/{servicios_map[servicio]}')

# Rutas para Farmacia
@app.route('/farmacia')
def catalogo_farmacia():
    productos = Producto.query.filter_by(disponible=True).all()
    return render_template('farmacia/catalogo.html', productos=productos)

@app.route('/farmacia/inventario')
@login_required
def inventario_farmacia():
    # Solo personal autorizado puede ver el inventario
    if current_user.rol not in ['admin', 'veterinario']:
        flash('No tienes permiso para acceder a esta sección.')
        return redirect(url_for('catalogo_farmacia'))
    
    productos = Producto.query.all()
    return render_template('farmacia/inventario.html', productos=productos)

@app.route('/farmacia/ventas')
@login_required
def ventas_farmacia():
    # Solo personal autorizado puede ver las ventas
    if current_user.rol not in ['admin', 'veterinario']:
        flash('No tienes permiso para acceder a esta sección.')
        return redirect(url_for('catalogo_farmacia'))
    
    ventas = Venta.query.order_by(Venta.fecha.desc()).all()
    return render_template('farmacia/ventas.html', ventas=ventas)

@app.route('/farmacia/recetas')
@login_required
def recetas_veterinarias():
    # Ver recetas según el rol
    if current_user.rol == 'cliente':
        # Cliente ve recetas para sus mascotas
        recetas = HistorialClinico.query.join(Paciente).filter(
            Paciente.propietario_id == current_user.id,
            HistorialClinico.tratamiento.isnot(None)
        ).order_by(HistorialClinico.fecha.desc()).all()
    else:
        # Veterinarios y admin ven todas las recetas
        recetas = HistorialClinico.query.filter(
            HistorialClinico.tratamiento.isnot(None)
        ).order_by(HistorialClinico.fecha.desc()).all()
    
    return render_template('farmacia/recetas.html', recetas=recetas)

# Rutas para Facturación
@app.route('/facturacion')
@login_required
def lista_facturas():
    if current_user.rol == 'cliente':
        # Cliente ve sus facturas
        facturas = Factura.query.filter_by(cliente_id=current_user.id).order_by(Factura.fecha.desc()).all()
    else:
        # Personal ve todas las facturas
        facturas = Factura.query.order_by(Factura.fecha.desc()).all()
    
    return render_template('facturacion/lista.html', facturas=facturas)

@app.route('/facturacion/nueva', methods=['GET', 'POST'])
@login_required
def nueva_factura():
    # Solo personal autorizado puede crear facturas
    if current_user.rol not in ['admin', 'veterinario']:
        flash('No tienes permiso para acceder a esta sección.')
        return redirect(url_for('lista_facturas'))
    
    if request.method == 'POST':
        cliente_id = request.form.get('cliente_id')
        productos = request.form.getlist('producto_id')
        cantidades = request.form.getlist('cantidad')
        servicios = request.form.getlist('servicio_id')
        
        # Crear venta
        venta = Venta(
            usuario_id=current_user.id,
            total=0.0  # Se actualizará después
        )
        db.session.add(venta)
        db.session.flush()  # Para obtener el ID de la venta
        
        total = 0.0
        
        # Agregar productos a la venta
        for i in range(len(productos)):
            if productos[i] and int(cantidades[i]) > 0:
                producto = Producto.query.get(productos[i])
                cantidad = int(cantidades[i])
                subtotal = producto.precio * cantidad
                
                detalle = DetalleVenta(
                    venta_id=venta.id,
                    producto_id=producto.id,
                    cantidad=cantidad,
                    precio_unitario=producto.precio,
                    subtotal=subtotal
                )
                
                # Actualizar stock
                producto.stock -= cantidad
                
                db.session.add(detalle)
                total += subtotal
        
        # Agregar servicios a la venta
        for servicio_id in servicios:
            if servicio_id:
                servicio = Servicio.query.get(servicio_id)
                detalle = DetalleVenta(
                    venta_id=venta.id,
                    servicio_id=servicio.id,
                    cantidad=1,
                    precio_unitario=servicio.precio,
                    subtotal=servicio.precio
                )
                
                db.session.add(detalle)
                total += servicio.precio
        
        # Actualizar total de la venta
        venta.total = total
        
        # Crear factura
        factura = Factura(
            numero=f"FAC-{datetime.now().strftime('%Y%m%d')}-{venta.id}",
            venta_id=venta.id,
            cliente_id=cliente_id,
            total=total
        )
        
        db.session.add(factura)
        db.session.commit()
        
        flash('Factura generada exitosamente.')
        return redirect(url_for('lista_facturas'))
    
    clientes = Usuario.query.filter_by(rol='cliente').all()
    productos = Producto.query.filter_by(disponible=True).all()
    servicios = Servicio.query.filter_by(disponible=True).all()
    
    return render_template('facturacion/nueva.html', 
                          clientes=clientes, 
                          productos=productos, 
                          servicios=servicios)


# Nueva función sin decorador de ruta
def init_datos_prueba():
    if Usuario.query.count() > 0:
        print("La base de datos ya está inicializada.")
        return

    # Las cuentas demo solo se crean con contraseñas configuradas localmente.
    demo_accounts = [
        ('DEMO_ADMIN_PASSWORD', 'admin@veterinaria.com', 'Administrador', 'Sistema', 'admin'),
        ('DEMO_VET_PASSWORD', 'vet@veterinaria.com', 'Doctor', 'Veterinario', 'veterinario'),
        ('DEMO_CLIENT_PASSWORD', 'cliente@ejemplo.com', 'Cliente', 'Ejemplo', 'cliente'),
    ]
    demo_passwords = [os.environ.get(item[0]) for item in demo_accounts]
    cliente = None
    if all(demo_passwords):
        usuarios = [
            Usuario(
                email=email,
                password=generate_password_hash(password, method='pbkdf2:sha256'),
                nombre=nombre,
                apellido=apellido,
                rol=rol
            )
            for (_, email, nombre, apellido, rol), password
            in zip(demo_accounts, demo_passwords)
        ]
        db.session.add_all(usuarios)
        db.session.commit()
        cliente = usuarios[2]
    else:
        print('Cuentas de demostración omitidas; configura DEMO_*_PASSWORD en .env.')

    # Crear servicios
    servicios = [
        Servicio(nombre='Consulta General', descripcion='Evaluación básica de salud y diagnóstico', precio=35.00, duracion_minutos=30),
        Servicio(nombre='Vacunación', descripcion='Administración de vacunas según el plan de salud', precio=25.00, duracion_minutos=15),
        Servicio(nombre='Cirugía', descripcion='Procedimientos quirúrgicos programados', precio=200.00, duracion_minutos=120),
        Servicio(nombre='Análisis de Laboratorio', descripcion='Pruebas diagnósticas de laboratorio', precio=45.00, duracion_minutos=20),
        Servicio(nombre='Peluquería', descripcion='Baño, corte y cuidado estético', precio=40.00, duracion_minutos=60),
        Servicio(nombre='Odontología', descripcion='Limpieza dental y tratamientos odontológicos', precio=80.00, duracion_minutos=45),
        Servicio(nombre='Hospitalización', descripcion='Cuidado intensivo y monitoreo 24/7', precio=100.00, duracion_minutos=1440),
        Servicio(nombre='Emergencias', descripcion='Atención inmediata para casos urgentes', precio=70.00, duracion_minutos=45)
    ]
    db.session.add_all(servicios)
    db.session.commit()

    # Crear productos
    productos = [
        Producto(nombre='Antibiótico Canino', descripcion='Para infecciones bacterianas', categoria='medicamento', precio=25.50, stock=50),
        Producto(nombre='Antiparasitario Felino', descripcion='Control de parásitos internos', categoria='medicamento', precio=18.75, stock=40),
        Producto(nombre='Alimento Premium Perros', descripcion='Alimento balanceado para perros adultos', categoria='alimento', precio=45.00, stock=30),
        Producto(nombre='Alimento Premium Gatos', descripcion='Alimento balanceado para gatos adultos', categoria='alimento', precio=40.00, stock=25),
        Producto(nombre='Collar Antipulgas', descripcion='Protección contra pulgas y garrapatas', categoria='accesorio', precio=15.50, stock=35),
        Producto(nombre='Champú Hipoalergénico', descripcion='Para mascotas con piel sensible', categoria='accesorio', precio=12.25, stock=20)
    ]
    db.session.add_all(productos)
    db.session.commit()

    if cliente is None:
        print('Datos de servicios y productos creados; sin cliente no se crea el paciente demo.')
        return

    # Crear paciente
    mascota = Paciente(
        nombre='Firulais',
        especie='Perro',
        raza='Mestizo',
        fecha_nacimiento=datetime.strptime('2020-01-15', '%Y-%m-%d'),
        genero='Macho',
        color='Marrón',
        peso=12.5,
        propietario_id=cliente.id
    )

    db.session.add(mascota)
    db.session.commit()

    print("✅ Datos iniciales creados correctamente.")

# Punto de entrada
if __name__ == '__main__':
    with app.app_context():
        init_datos_prueba()
    app.run(debug=os.environ.get('FLASK_DEBUG') == '1')
    
