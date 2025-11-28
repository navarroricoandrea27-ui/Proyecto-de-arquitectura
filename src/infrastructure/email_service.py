
from flask_mail import Message
from flask import current_app, url_for
from src.common.vars import HOME_HOST

class EmailService:
    def send_approval_email(self, recipient_email: str, file_id: str, filename: str):
        try:
            # Genera el enlace completo a la ruta de aprobación.
            # Intentamos usar url_for (si hay contexto de request); si falla, construimos un fallback.
            try:
                approval_link = url_for('approve_file', file_id=file_id, _external=True)
            except Exception:
                approval_link = f"http://127.0.0.1:{HOME_HOST}/approve/{file_id}"

            subject = f"Acción requerida: Aprobar firma de '{filename}'"
            text_body = f"""
Solicitud de aprobación para producción

El archivo '{filename}' fue subido y requiere su aprobación para ser firmado.
Abra el siguiente enlace para revisar y aprobar:
{approval_link}

Si no reconoce esta solicitud, ignore este correo.
"""

            html_body = f"""
<div style='font-family: Arial, Helvetica, sans-serif; color: #222;'>
  <h2 style='color: #6b21a8; margin-bottom: 6px;'>Solicitud de aprobación</h2>
  <p>El archivo <strong>{filename}</strong> fue subido y está pendiente de su aprobación para producción.</p>
  <p style='margin: 12px 0;'><a href="{approval_link}" style='display:inline-block;padding:10px 18px;background:#A78BFA;color:#fff;border-radius:8px;text-decoration:none;'>Aprobar y Firmar</a></p>
  <p style='font-size:0.9em;color:#6b7280;'>Si no solicitó esta acción, puede ignorar este correo.</p>
</div>
"""

            msg = Message(subject=subject, recipients=[recipient_email], body=text_body, html=html_body)
            current_app.mail.send(msg)
            # Registro de éxito
            try:
                with open('email_send.log', 'a', encoding='utf-8') as fh:
                    fh.write(f"OK|{recipient_email}|{file_id}|{filename}\n")
            except Exception:
                pass
            print(f"✅ Correo de aprobación enviado a {recipient_email}")
            return True

        except Exception as e:
            # Registrar el error en un log para diagnóstico
            try:
                with open('email_send.log', 'a', encoding='utf-8') as fh:
                    fh.write(f"ERR|{recipient_email}|{file_id}|{filename}|{type(e).__name__}:{e}\n")
            except Exception:
                pass
            print(f"❌ Error enviando correo: {e}")
            return False