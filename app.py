import os
from flask import Flask, render_template, redirect, url_for, flash
from flask_login import current_user 
from config import get_config
from models import db, login_manager, User
from utils.filters import register_filters

def create_app():
    """Factory para crear la aplicación Flask"""
    app = Flask(__name__)
    
    # Cargar configuración
    config = get_config()
    app.config.from_object(config)
    
    # Inicializar extensiones
    db.init_app(app)
    login_manager.init_app(app)
    
    # Configurar login manager
    login_manager.login_view = 'auth.login'
    login_manager.login_message = 'Debes iniciar sesión para acceder a esta página.'
    login_manager.login_message_category = 'warning'
    
    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))
    
    # Crear carpetas necesarias
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    os.makedirs(os.path.join(app.config['UPLOAD_FOLDER'], 'comprobantes'), exist_ok=True)
    
    # Registrar blueprints (rutas)
    from routes.auth import auth_bp
    from routes.dashboard import dashboard_bp
    from routes.rendiciones import rendiciones_bp
    from routes.aprobaciones import aprobaciones_bp
    from routes.usuarios import usuarios_bp
    from routes.reportes import reportes_bp
    from routes.notificaciones import notificaciones_bp
    
    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(rendiciones_bp)
    app.register_blueprint(aprobaciones_bp)
    app.register_blueprint(usuarios_bp)
    app.register_blueprint(reportes_bp)
    app.register_blueprint(notificaciones_bp)
    
    # Registrar filtros personalizados
    register_filters(app)
    
    # Context processor para variables globales
    @app.context_processor
    def inject_globals():
        notificaciones_count = 0
        if current_user.is_authenticated:
            notificaciones_count = current_user.get_notificaciones_no_leidas()
        
        return {
            'notificaciones_count': notificaciones_count,
            'app_name': 'Sistema de Rendiciones Primar'
        }
    
    # Ruta principal
    @app.route('/')
    def index():
        if current_user.is_authenticated:
            return redirect(url_for('dashboard.index'))
        return redirect(url_for('auth.login'))
    
    # Manejadores de errores
    @app.errorhandler(404)
    def not_found(error):
        return render_template('errors/404.html'), 404
    
    @app.errorhandler(403)
    def forbidden(error):
        return render_template('errors/403.html'), 403
    
    @app.errorhandler(500)
    def internal_error(error):
        db.session.rollback()
        return render_template('errors/500.html'), 500
    
    # Comando para crear las tablas
    @app.cli.command()
    def init_db():
        """Inicializa la base de datos"""
        db.create_all()
        print('Base de datos inicializada correctamente')
    
    # Comando para crear usuario admin
    @app.cli.command()
    def create_admin():
        """Crea un usuario administrador"""
        from models import User
        
        admin = User.query.filter_by(email='admin@primar.cl').first()
        if admin:
            print('El usuario admin ya existe')
            return
        
        admin = User(
            nombre='Administrador',
            email='admin@primar.cl',
            rol='admin',
            activo=True,
            email_verificado=True
        )
        admin.set_password('Admin123!')
        
        db.session.add(admin)
        db.session.commit()
        
        print('Usuario administrador creado:')
        print('Email: admin@primar.cl')
        print('Contraseña: Admin123!')
    
    return app


if __name__ == '__main__':
    app = create_app()
    
    # Crear tablas si no existen
    with app.app_context():
        db.create_all()
    
    # Ejecutar aplicación
    app.run(
        host='0.0.0.0',
        port=5000,
        debug=app.config['DEBUG']
    )