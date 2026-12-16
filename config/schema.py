from django.http import HttpResponse, JsonResponse


def openapi_schema(request):
    schema = {
        "openapi": "3.0.3",
        "info": {
            "title": "KB Chatbot API",
            "version": "1.0.0",
            "description": "SaaS knowledge-base chatbot API. Company endpoints use session auth (cookie). Chat endpoints use `api_key`.",
        },
        "servers": [{"url": "/"}],
        "tags": [
            {"name": "Auth"},
            {"name": "Company"},
            {"name": "Documents"},
            {"name": "Chat"},
            {"name": "Widget"},
            {"name": "Admin"},
        ],
        "paths": {
            "/companies/register/": {
                "post": {
                    "tags": ["Auth"],
                    "summary": "Register a company",
                    "requestBody": {
                        "required": True,
                        "content": {"application/json": {"schema": {
                            "type": "object",
                            "required": ["company_name", "email", "password"],
                            "properties": {
                                "company_name": {"type": "string"},
                                "email": {"type": "string", "format": "email"},
                                "password": {"type": "string", "format": "password"},
                            },
                        }}},
                    },
                    "responses": {"201": {"description": "Registered"}, "400": {"description": "Missing fields"}, "409": {"description": "Email exists"}},
                }
            },
            "/companies/login/": {
                "post": {
                    "tags": ["Auth"],
                    "summary": "Login (company or super admin)",
                    "requestBody": {
                        "required": True,
                        "content": {"application/json": {"schema": {
                            "type": "object",
                            "required": ["email", "password"],
                            "properties": {"email": {"type": "string"}, "password": {"type": "string", "format": "password"}},
                        }}},
                    },
                    "responses": {"200": {"description": "Logged in (session cookie set)"}, "401": {"description": "Invalid credentials"}},
                }
            },
            "/companies/logout/": {
                "post": {"tags": ["Auth"], "summary": "Logout", "responses": {"200": {"description": "Logged out"}, "401": {"description": "Not logged in"}}}
            },
            "/companies/forgot-password/": {
                "post": {
                    "tags": ["Auth"],
                    "summary": "Request password reset link",
                    "requestBody": {"required": True, "content": {"application/json": {"schema": {"type": "object", "properties": {"email": {"type": "string"}}}}}},
                    "responses": {"200": {"description": "Reset email sent if account exists"}},
                }
            },
            "/companies/check-reset-token/": {
                "get": {
                    "tags": ["Auth"],
                    "summary": "Validate password reset token",
                    "parameters": [{"name": "token", "in": "query", "required": True, "schema": {"type": "string"}}],
                    "responses": {"200": {"description": "Token valid"}, "400": {"description": "Invalid/expired"}},
                }
            },
            "/companies/reset-password/": {
                "post": {
                    "tags": ["Auth"],
                    "summary": "Reset password with token",
                    "requestBody": {"required": True, "content": {"application/json": {"schema": {
                        "type": "object", "required": ["token", "new_password"],
                        "properties": {"token": {"type": "string"}, "new_password": {"type": "string", "format": "password"}},
                    }}}},
                    "responses": {"200": {"description": "Password updated"}, "400": {"description": "Invalid/expired token"}},
                }
            },
            "/companies/change-password/": {
                "post": {
                    "tags": ["Company"],
                    "summary": "Change password (logged-in company)",
                    "requestBody": {"required": True, "content": {"application/json": {"schema": {
                        "type": "object", "required": ["current_password", "new_password"],
                        "properties": {"current_password": {"type": "string"}, "new_password": {"type": "string"}},
                    }}}},
                    "responses": {"200": {"description": "Changed"}, "400": {"description": "Wrong/missing"}, "401": {"description": "Unauthorized"}},
                }
            },
            "/companies/settings/": {
                "get": {"tags": ["Company"], "summary": "Get company settings", "responses": {"200": {"description": "Settings"}, "401": {"description": "Unauthorized"}, "403": {"description": "Pending approval"}}},
                "patch": {
                    "tags": ["Company"],
                    "summary": "Update company settings",
                    "requestBody": {"required": True, "content": {"application/json": {"schema": {
                        "type": "object",
                        "properties": {"allowed_domain": {"type": "string", "example": "example.com"}, "color": {"type": "string", "example": "#4f46e5"}},
                    }}}},
                    "responses": {"200": {"description": "Updated"}, "400": {"description": "Invalid fields"}},
                },
            },
            "/companies/revoke-api-key/": {
                "post": {"tags": ["Company"], "summary": "Revoke and regenerate API key", "responses": {"200": {"description": "New API key returned"}}}
            },
            "/kb/upload/": {
                "post": {
                    "tags": ["Documents"],
                    "summary": "Upload a knowledge-base document",
                    "requestBody": {"required": True, "content": {"multipart/form-data": {"schema": {
                        "type": "object", "required": ["file"],
                        "properties": {"file": {"type": "string", "format": "binary"}},
                    }}}},
                    "responses": {"201": {"description": "Queued for processing"}, "400": {"description": "Invalid file"}},
                }
            },
            "/kb/url/": {
                "post": {
                    "tags": ["Documents"],
                    "summary": "Add a URL as a document source",
                    "requestBody": {"required": True, "content": {"application/json": {"schema": {
                        "type": "object", "required": ["url"], "properties": {"url": {"type": "string", "format": "uri"}},
                    }}}},
                    "responses": {"201": {"description": "Queued"}, "400": {"description": "Invalid URL"}},
                }
            },
            "/kb/list/": {
                "get": {"tags": ["Documents"], "summary": "List company documents", "responses": {"200": {"description": "Document list"}}}
            },
            "/kb/delete/{document_id}/": {
                "delete": {
                    "tags": ["Documents"],
                    "summary": "Delete a document and its chunks",
                    "parameters": [{"name": "document_id", "in": "path", "required": True, "schema": {"type": "integer"}}],
                    "responses": {"200": {"description": "Deleted"}, "404": {"description": "Not found"}},
                }
            },
            "/kb/replace/{document_id}/": {
                "post": {
                    "tags": ["Documents"],
                    "summary": "Replace a document file",
                    "parameters": [{"name": "document_id", "in": "path", "required": True, "schema": {"type": "integer"}}],
                    "requestBody": {"required": True, "content": {"multipart/form-data": {"schema": {
                        "type": "object", "required": ["file"], "properties": {"file": {"type": "string", "format": "binary"}},
                    }}}},
                    "responses": {"202": {"description": "Replacement queued"}, "400": {"description": "Invalid"}, "404": {"description": "Not found"}},
                }
            },
            "/kb/documents/{document_id}/status/": {
                "get": {
                    "tags": ["Documents"],
                    "summary": "Get document processing status",
                    "parameters": [{"name": "document_id", "in": "path", "required": True, "schema": {"type": "integer"}}],
                    "responses": {"200": {"description": "Status"}, "404": {"description": "Not found"}},
                }
            },
            "/chat/": {
                "post": {
                    "tags": ["Chat"],
                    "summary": "Send a chat message",
                    "requestBody": {"required": True, "content": {"application/json": {"schema": {
                        "type": "object", "required": ["api_key", "message"],
                        "properties": {
                            "api_key": {"type": "string"},
                            "conversation_id": {"type": "string", "nullable": True},
                            "message": {"type": "string", "maxLength": 1000},
                        },
                    }}}},
                    "responses": {"200": {"description": "Reply"}, "400": {"description": "Bad request"}, "401": {"description": "Invalid API key"}, "403": {"description": "Not allowed"}},
                }
            },
            "/conversation-history/": {
                "get": {
                    "tags": ["Chat"],
                    "summary": "Get conversation history",
                    "parameters": [
                        {"name": "api_key", "in": "query", "required": True, "schema": {"type": "string"}},
                        {"name": "conversation_id", "in": "query", "required": True, "schema": {"type": "string"}},
                    ],
                    "responses": {"200": {"description": "Messages"}, "401": {"description": "Invalid API key"}},
                }
            },
            "/widget/{api_key}.js": {
                "get": {
                    "tags": ["Widget"],
                    "summary": "Embeddable chat widget script",
                    "parameters": [{"name": "api_key", "in": "path", "required": True, "schema": {"type": "string"}}],
                    "responses": {"200": {"description": "JavaScript widget"}, "404": {"description": "Invalid API key"}},
                }
            },
            "/widget-demo/{api_key}/": {
                "get": {
                    "tags": ["Widget"],
                    "summary": "Widget demo page (DEBUG only)",
                    "parameters": [{"name": "api_key", "in": "path", "required": True, "schema": {"type": "string"}}],
                    "responses": {"200": {"description": "Demo HTML"}, "404": {"description": "Not found"}},
                }
            },
            "/companies/admin/companies/": {
                "get": {"tags": ["Admin"], "summary": "List all companies (super admin)", "responses": {"200": {"description": "Companies"}, "401": {"description": "Unauthorized"}, "403": {"description": "Not super admin"}}}
            },
            "/companies/admin/companies/approve/": {
                "patch": {
                    "tags": ["Admin"],
                    "summary": "Approve or unapprove a company (super admin)",
                    "requestBody": {"required": True, "content": {"application/json": {"schema": {
                        "type": "object", "required": ["company_id", "is_approved"],
                        "properties": {"company_id": {"type": "integer"}, "is_approved": {"type": "boolean"}},
                    }}}},
                    "responses": {"200": {"description": "Updated"}, "404": {"description": "Not found"}},
                }
            },
        },
    }
    return JsonResponse(schema)


def swagger_ui(request):
    html = """<!doctype html>
<html>
  <head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <title>KB Chatbot API Docs</title>
    <link rel="stylesheet" href="https://unpkg.com/swagger-ui-dist@5/swagger-ui.css" />
  </head>
  <body>
    <div id="swagger-ui"></div>
    <script src="https://unpkg.com/swagger-ui-dist@5/swagger-ui-bundle.js"></script>
    <script>
      window.ui = SwaggerUIBundle({ url: '/api/schema/', dom_id: '#swagger-ui', presets: [SwaggerUIBundle.presets.apis], layout: 'BaseLayout' });
    </script>
  </body>
</html>"""
    return HttpResponse(html, content_type="text/html; charset=utf-8")
