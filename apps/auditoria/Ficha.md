# Auditoría · Consultar el historial del admin
1. Localiza LogEntry en django.contrib.admin. Django guarda las altas, cambios y bajas realizados mediante el admin. Las operaciones de las vistas públicas requieren instrumentación adicional para quedar auditadas.
2. Lee views.py. La vista requiere admin.view_logentry y pagina las entradas por fecha.
3. Entra al admin como superusuario y edita el nombre de una protectora ficticia. Abre /auditoria/ y comprueba la fecha, el actor, el objeto y la acción.
4. Abre la misma URL como usuario ordinario sin el permiso. Debe devolver 403.
Prompt: «Con esta vista explica cómo se identifica al actor, por qué se exige este permiso y cómo probarías que un usuario ordinario no ve el historial».
