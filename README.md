# pibiAssistant

> Habla con tu sitio ERPNext. pibiAssistant permite a Claude, ChatGPT y otros
> LLMs compatibles con MCP trabajar directamente con tus facturas, clientes,
> stock, flujos de trabajo y apps personalizadas — dentro de los permisos de
> ERPNext, con cada llamada registrada.

[![Python](https://img.shields.io/badge/python-3.10%2B-blue)](https://github.com/pibico/pibiassistant)
[![License](https://img.shields.io/badge/license-AGPL--3.0-green)](LICENSE)
[![MCP](https://img.shields.io/badge/MCP-2025--06--18-orange)](https://modelcontextprotocol.io)
[![Tools](https://img.shields.io/badge/tools-48-brightgreen)](#qué-obtienes)

---

## AIDA Chat

pibiAssistant incluye **AIDA** (Asistente Inteligente De pibiCo) — un chat
integrado en Frappe Desk y una SPA en `/aida`, conectado al servicio AIDA cuyas
URL y claves se configuran en **PA Core Settings**. El chat solo habla con AIDA:
las claves de los proveedores de IA, el OCR de compras, whisper y las reuniones
son de pibiaid, y esta app no la usa ni la llama.

- **Widget en el Desk**: aparece en cada página de Frappe Desk.
- **SPA completa**: disponible en `/aida` con historial, streaming y herramientas.
- **Conversión de documentos y OCR**: PDF/imágenes a markdown vía la API Convert de AIDA.
- **Transcripción de voz**: audio a texto vía la API Voice de AIDA.
- **Aviso de privacidad**: cada usuario lo acepta una vez antes de su primer mensaje;
  hasta entonces el servidor rechaza sus mensajes.

### Configuración

1. Abre **PA Core Settings** en el Desk.
2. En la pestaña **AIDA Chat**, activa el checkbox y configura las APIs:
   - **Chat API**: URL y API key del servicio LLM
   - **Convert API**: URL y API key del servicio de conversión
   - **Voice API**: URL y API key del servicio de transcripción
3. Pulsa **Refresh Models** para cargar providers y modelos disponibles.
4. Pulsa **Test AIDA APIs** para verificar conectividad.

No requiere `bench restart` — el toggle se aplica inmediatamente.

### Actualizar desde versiones anteriores

PA Cloud (registro, créditos, facturación, triggers de workflows), la app
móvil AIDA Mobile, el modo de proveedores directos, el OCR local y las
herramientas `run_python_code` y `run_database_query` se han retirado.
`bench migrate` aplica los patches de `patches/v3_1` y `patches/v3_2`, que
quitan sus DocTypes, clientes OAuth y ajustes, y dejan cerrados por defecto
el registro OAuth abierto y las herramientas de escritura.

---

## Servidor MCP (BYO-LLM)

pibiAssistant es también un servidor MCP completo. Conecta cualquier
cliente MCP (Claude Desktop, Cursor, ChatGPT desktop, MCP Inspector) a
tus datos de Frappe/ERPNext. Tú eliges el LLM y pagas tu propia factura.

### Instalación

```bash
cd frappe-bench
bench get-app https://github.com/pibico/pibiassistant
bench --site <tu-sitio> install-app pibiassistant
```

Requiere Frappe v15, ERPNext (`required_apps`) y Python 3.10+. La interfaz de chat es JS vanilla
sin paso de compilación; Node solo hace falta para los tests de la SPA
(`node --test pibiassistant/public/aida/tests`).

### Conectar tu LLM

1. Ve a **PA Core Settings** y copia la **MCP Endpoint URL**.
2. Activa un momento **Enable Dynamic Client Registration** (está apagado
   por defecto: mientras está activo cualquiera puede registrar un cliente).
3. En **Claude Desktop → Settings → Connectors → Add Custom Connector**,
   pega la URL, haz click en **Add**, luego en **Connect**, inicia sesión
   con tu cuenta ERPNext y autoriza.
4. Apaga otra vez el registro y añade el id del nuevo OAuth Client a
   **MCP Allowed OAuth Clients**: el endpoint MCP solo acepta tokens de los
   clientes de esa lista (las API key/secret de usuario no se ven afectadas).
5. Pregunta algo — por ejemplo, *"Lista todas las facturas pendientes."*

---

## Qué obtienes

Expone **48 herramientas** para las operaciones diarias:

| Categoría | Herramientas |
|---|---|
| Documentos | `get_document`, `list_documents`, `create_document`, `update_document`, `delete_document`, `submit_document`, `cancel_document`, `amend_document`, `rename_document`, `create_from_document`, `get_linked_documents`, `get_document_history`, `get_document_pdf` |
| Colaboración | `add_comment`, `assign_document` |
| Búsqueda | `search_documents`, `search`, `fetch` |
| Totales | `aggregate_documents` |
| Reportes | `report_list`, `report_requirements`, `generate_report`, `export_data` |
| Contabilidad y stock | `create_journal_entry`, `get_account_balance`, `get_overdue_invoices`, `get_stock_balance` |
| Aprobaciones | `get_pending_approvals`, `run_workflow` |
| Schema | `get_doctype_info` |
| Analítica | `analyze_business_data` |
| Archivos | `extract_file_content`, `attach_file`, `create_upload_link`, `generate_document` |
| Correo | `send_email` |
| Skills | `get_skill`, `get_skill_file` |
| AIDA | `get_aida_status` |
| Navegador | `browser_get_page_context`, `browser_get_form_data`, `browser_navigate_to`, `browser_wait_for_page`, `browser_take_screenshot`, `browser_capture_diagnostics` |
| Dashboards | `create_dashboard`, `create_dashboard_chart`, `list_user_dashboards` |

Las herramientas que no son de solo lectura nacen restringidas a System
Manager; un administrador abre cada una a los roles que quiera en
**PA Tool Configuration**. Una herramienta sin configuración solo la usa un
System Manager.

---

## Skills y Prompt Templates

**Skills** son instrucciones reutilizables almacenadas como documentos
`PA Skill`. Cada skill tiene un `skill_id`, descripción y contenido
markdown. El LLM los consulta bajo demanda.

**Prompt Templates** son puntos de partida con argumentos tipados
(dropdowns, fechas, booleanos). Los autores los publican desde el admin;
los usuarios eligen uno, completan los argumentos y el prompt se envía
al LLM.

---

## Schema en vivo

pibiAssistant lee el schema desde la API de metadatos de Frappe en cada
llamada. No mantiene copia propia — DocTypes personalizados, Custom Fields
y Property Setters son visibles inmediatamente. Los permisos se evalúan
por llamada contra el usuario solicitante.

---

## Extiende con tus propias herramientas

Usa el hook `assistant_tools` en el `hooks.py` de tu app Frappe. Las
herramientas viajan con la app, sobreviven actualizaciones y están
limitadas a tu modelo de datos. El mismo patrón funciona para Skills
vía el hook `assistant_skills`.

---

## Autenticación y seguridad

OAuth 2.0 con PKCE — el LLM nunca ve la contraseña del usuario. Cada
llamada está limitada a los roles y permisos del usuario en Frappe/ERPNext.
Cada operación se registra en `PA Audit Log` (quién, qué herramienta, sobre
qué documento y el resultado; la salida solo se guarda cuando hay error, para
no copiar datos personales). El endpoint MCP solo acepta tokens de los
clientes OAuth permitidos y el registro OAuth abierto está apagado por defecto.

---

## Licencia

AGPL-3.0 — ver [LICENSE](LICENSE).

## Contribuir

Contribuciones bienvenidas. Ver [Contributing.md](Contributing.md).
