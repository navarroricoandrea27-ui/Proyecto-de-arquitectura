from flask import request, jsonify, render_template, current_app
from src.application.use_cases import UploadBinaryUseCase, SignBinaryUseCase, ApproveBinaryUseCase
from src.infrastructure.file_repository import FileRepository
from src.infrastructure.json_repository import JsonRepository
from src.infrastructure.email_service import EmailService
from src.domain.services import SigningService
from src.domain.models import BinaryFile

def register_routes(app):
    @app.route('/')
    def home():
        return render_template('home.html')

    @app.route('/files', methods=['GET'])
    def list_files():
        return jsonify(JsonRepository().list_records()), 200

    @app.route('/upload', methods=['POST'])
    def upload_binary():
        file = request.files['file']
        environment = request.form.get('environment', 'dev')
        
        # Usamos el correo configurado en main.py como destino
        target_email = app.config['MAIL_USERNAME']

        use_case = UploadBinaryUseCase(
            FileRepository(), 
            JsonRepository(), 
            EmailService()
        )
        
        binary = use_case.execute(file, environment, target_email)
        return jsonify(binary.to_dict())

    @app.route("/sign", methods=["POST"])
    def sign_file():
        data = request.get_json()
        use_case = SignBinaryUseCase(FileRepository(), JsonRepository(), SigningService())
        result = use_case.execute(data.get("file_id"))
        if result: return jsonify(result.to_dict()), 200
        return jsonify({"error": "Error signing"}), 500
    # --- RUTA QUE SE ABRE DESDE EL CORREO ---
    @app.route('/approve/<file_id>', methods=['GET'])
    def approve_file(file_id):
        # Intentamos firmar el archivo y obtener información para mostrar al usuario
        sign_use_case = SignBinaryUseCase(FileRepository(), JsonRepository(), SigningService())
        result = sign_use_case.execute(file_id)

        if result:
            # Mostrar una página de confirmación más amigable y con estilo pastel
            filename = result.filename or 'archivo'
            signature = getattr(result, 'signature', '') or ''
            short_sig = signature[:16] + '...' if signature else 'N/A'
            signed_url = getattr(result, 'signed_path', '') or ''

            return f"""
            <html>
            <head>
                <meta charset='utf-8'>
                <title>Archivo Aprobado</title>
                <style>
                    body{{font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Arial; background: linear-gradient(180deg,#fbfbff,#f6f7fb); color:#1f2937; padding:40px;}}
                    .card{{max-width:720px;margin:40px auto;background:#fff;border-radius:12px;padding:28px;box-shadow:0 10px 30px rgba(46,52,86,0.06);border:1px solid #e6e9f2}}
                    h1{{color:#6b21a8;margin:0 0 8px 0}}
                    p{{color:#374151}}
                    .meta{{font-family:monospace;background:#f8fafc;padding:10px;border-radius:8px;margin-top:12px;color:#374151}}
                    a.button{{display:inline-block;margin-top:16px;padding:10px 16px;background:#A78BFA;color:#fff;text-decoration:none;border-radius:10px}}
                </style>
            </head>
            <body>
                <div class='card'>
                    <h1>¡Archivo Aprobado y Firmado! ✅</h1>
                    <p>El archivo <strong>{filename}</strong> ha sido aprobado y firmado correctamente.</p>
                    <div class='meta'>Firma (hash): {short_sig}</div>
                    {f"<p>Descargar archivo firmado: <a href=\"{signed_url}\">Abrir</a></p>" if signed_url else ''}
                    <p style='margin-top:18px'>Puede cerrar esta ventana y regresar al panel.</p>
                    <a class='button' href='/'>Volver al Panel</a>
                </div>
            </body>
            </html>
            """
        else:
            return "<div style='font-family:sans-serif;padding:30px;'><h1 style='color:#dc2626'>Error</h1><p>El archivo no existe o no se pudo firmar.</p></div>"
    
    @app.route('/clear', methods=['POST'])
    def clear_history():
        try:
            JsonRepository().delete_all()
            FileRepository().delete_all()
            return jsonify({"msg": "ok"}), 200
        except: return jsonify({"error": "err"}), 500