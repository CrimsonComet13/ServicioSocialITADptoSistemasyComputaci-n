from app import create_app

# Creamos la instancia de la aplicación llamando a la función del __init__.py
app = create_app()

if __name__ == '__main__':
    # Ejecutamos la aplicación en modo debug para ver errores en tiempo real
    # El puerto por defecto es el 5000
    app.run(debug=True)