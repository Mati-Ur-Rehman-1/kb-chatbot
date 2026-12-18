from django.http import HttpResponse, JsonResponse


def openapi_schema(request):
    schema = {
        "openapi": "3.0.3",
        "info": {
            "title": "KB Chatbot API",
            "version": "1.0.0",
            "description": (
                "SaaS knowledge-base chatbot API. "
                "Company/admin endpoints use Django session auth (cookie `sessionid`). "
                "Chat endpoints use `api_key` (body/query/path as documented)."
            ),
        },
        "servers": [{"url": "/"}],
        "components": {
            "securitySchemes": {
                "cookieAuth": {
                    "type": "apiKey",
                    "in": "cookie",
                    "name": "sessionid",
                    "description": "Django session cookie set by /companies/auth/login/.",
                }
            },
            "schemas": {
                "Error": {
                    "type": "object",
                    "properties": {"error": {"type": "string"}},
                    "required": ["error"],
                },
                "Message": {
                    "type": "object",
                    "properties": {"message": {"type": "string"}},
                    "required": ["message"],
                },
            },
        },
        "tags": [
            {"name": "Auth"},
            {"name": "Company"},
            {"name": "Documents"},
            {"name": "Chat"},
            {"name": "Widget"},
            {"name": "Admin"},
        ],
        "paths": {
            "/companies/auth/register/": {
                "post": {
                    "tags": ["Auth"],
                    "summary": "Register a company",
                    "security": [],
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
                    "responses": {
                        "201": {"description": "Registered", "content": {"application/json": {"schema": {
                            "type": "object",
                            "properties": {
                                "message": {"type": "string"},
                                "company_id": {"type": "integer"},
                                "is_approved": {"type": "boolean"},
                            },
                        }}}},
                        "400": {"description": "Missing fields", "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Error"}}}},
                        "409": {"description": "Email exists", "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Error"}}}},
                    },
                }
            },
            "/companies/auth/login/": {
                "post": {
                    "tags": ["Auth"],
                    "summary": "Login (company or super admin)",
                    "description": "On success sets Django session cookie. Response shape depends on role.",
                    "security": [],
                    "requestBody": {
                        "required": True,
                        "content": {"application/json": {"schema": {
                            "type": "object",
                            "required": ["email", "password"],
                            "properties": {
                                "email": {"type": "string", "format": "email"},
                                "password": {"type": "string", "format": "password"},
                            },
                        }}},
                    },
                    "responses": {
                        "200": {"description": "Logged in (session cookie set)", "content": {"application/json": {"schema": {
                            "oneOf": [
                                {"type": "object", "properties": {"role": {"type": "string", "enum": ["super_admin"]}, "admin_id": {"type": "integer"}}, "required": ["role", "admin_id"]},
                                {"type": "object", "properties": {"role": {"type": "string", "enum": ["company_owner"]}, "company_id": {"type": "integer"}, "is_approved": {"type": "boolean"}, "api_key": {"type": "string"}}, "required": ["role", "company_id", "is_approved", "api_key"]},
                            ]
                        }}}},
                        "400": {"description": "Missing fields", "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Error"}}}},
                        "401": {"description": "Invalid credentials", "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Error"}}}},
                    },
                }
            },
            "/companies/auth/logout/": {
                "post": {
                    "tags": ["Auth"],
                    "summary": "Logout",
                    "security": [{"cookieAuth": []}],
                    "responses": {
                        "200": {"description": "Logged out", "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Message"}}}},
                        "401": {"description": "Not logged in", "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Error"}}}},
                    },
                }
            },
            "/companies/auth/forgot-password/": {
                "post": {
                    "tags": ["Auth"],
                    "summary": "Request password reset link",
                    "security": [],
                    "requestBody": {"required": True, "content": {"application/json": {"schema": {
                        "type": "object",
                        "required": ["email"],
                        "properties": {"email": {"type": "string", "format": "email"}},
                    }}}},
                    "responses": {"200": {"description": "Reset email sent if account exists", "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Message"}}}}},
                }
            },
            "/companies/auth/check-reset-token/": {
                "get": {
                    "tags": ["Auth"],
                    "summary": "Validate password reset token",
                    "security": [],
                    "parameters": [{"name": "token", "in": "query", "required": True, "schema": {"type": "string"}}],
                    "responses": {
                        "200": {"description": "Token valid", "content": {"application/json": {"schema": {"type": "object", "properties": {"valid": {"type": "boolean"}}}}}},
                        "400": {"description": "Invalid/expired", "content": {"application/json": {"schema": {"type": "object", "properties": {"valid": {"type": "boolean"}}}}}},
                    },
                }
            },
            "/companies/auth/reset-password/": {
                "post": {
                    "tags": ["Auth"],
                    "summary": "Reset password with token",
                    "security": [],
                    "requestBody": {"required": True, "content": {"application/json": {"schema": {
                        "type": "object",
                        "required": ["token", "new_password"],
                        "properties": {"token": {"type": "string"}, "new_password": {"type": "string", "format": "password"}},
                    }}}},
                    "responses": {
                        "200": {"description": "Password updated", "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Message"}}}},
                        "400": {"description": "Invalid/expired token or missing fields", "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Error"}}}},
                    },
                }
            },
            "/companies/auth/change-password/": {
                "post": {
                    "tags": ["Company"],
                    "summary": "Change password (logged-in company)",
                    "security": [{"cookieAuth": []}],
                    "requestBody": {"required": True, "content": {"application/json": {"schema": {
                        "type": "object",
                        "required": ["current_password", "new_password"],
                        "properties": {"current_password": {"type": "string", "format": "password"}, "new_password": {"type": "string", "format": "password"}},
                    }}}},
                    "responses": {
                        "200": {"description": "Changed", "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Message"}}}},
                        "400": {"description": "Wrong/missing fields", "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Error"}}}},
                        "401": {"description": "Unauthorized", "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Error"}}}},
                    },
                }
            },
            "/companies/company/settings/": {
                "get": {
                    "tags": ["Company"],
                    "summary": "Get company settings",
                    "security": [{"cookieAuth": []}],
                    "responses": {
                        "200": {"description": "Settings", "content": {"application/json": {"schema": {
                            "type": "object",
                            "properties": {
                                "company_name": {"type": "string"},
                                "email": {"type": "string", "format": "email"},
                                "allowed_domain": {"type": "string", "nullable": True},
                                "api_key": {"type": "string", "nullable": True},
                                "color": {"type": "string"},
                            },
                        }}}},
                        "401": {"description": "Unauthorized", "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Error"}}}},
                        "403": {"description": "Pending approval", "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Error"}}}},
                    },
                },
                "patch": {
                    "tags": ["Company"],
                    "summary": "Update company settings",
                    "description": "Provide at least one field. allowed_domain must be non-empty, contain no spaces or '/', and contain a '.'. color must be a lowercase hex value like #4f46e5.",
                    "security": [{"cookieAuth": []}],
                    "requestBody": {"required": True, "content": {"application/json": {"schema": {
                        "type": "object",
                        "properties": {
                            "allowed_domain": {"type": "string", "example": "example.com"},
                            "color": {"type": "string", "example": "#4f46e5"},
                        },
                    }}}},
                    "responses": {
                        "200": {"description": "Updated", "content": {"application/json": {"schema": {
                            "type": "object",
                            "properties": {"message": {"type": "string"}, "allowed_domain": {"type": "string", "nullable": True}, "color": {"type": "string"}},
                        }}}},
                        "400": {"description": "Invalid/missing fields", "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Error"}}}},
                        "401": {"description": "Unauthorized", "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Error"}}}},
                        "403": {"description": "Pending approval", "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Error"}}}},
                    },
                },
            },
            "/companies/company/revoke-api-key/": {
                "post": {
                    "tags": ["Company"],
                    "summary": "Revoke and regenerate API key",
                    "security": [{"cookieAuth": []}],
                    "responses": {
                        "200": {"description": "New API key returned", "content": {"application/json": {"schema": {"type": "object", "properties": {"message": {"type": "string"}, "api_key": {"type": "string"}}}}}},
                        "401": {"description": "Unauthorized", "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Error"}}}},
                        "403": {"description": "Pending approval", "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Error"}}}},
                    },
                }
            },
            "/kb/upload/": {
                "post": {
                    "tags": ["Documents"],
                    "summary": "Upload a knowledge-base document",
                    "security": [{"cookieAuth": []}],
                    "requestBody": {"required": True, "content": {"multipart/form-data": {"schema": {
                        "type": "object", "required": ["file"],
                        "properties": {"file": {"type": "string", "format": "binary"}},
                    }}}},
                    "responses": {
                        "201": {"description": "Queued for processing", "content": {"application/json": {"schema": {"type": "object", "properties": {"document_id": {"type": "integer"}, "file_name": {"type": "string"}, "status": {"type": "string"}}}}}},
                        "400": {"description": "Invalid file", "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Error"}}}},
                        "401": {"description": "Unauthorized", "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Error"}}}},
                        "403": {"description": "Pending approval", "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Error"}}}},
                    },
                }
            },
            "/kb/url/": {
                "post": {
                    "tags": ["Documents"],
                    "summary": "Add a URL as a document source",
                    "security": [{"cookieAuth": []}],
                    "requestBody": {"required": True, "content": {"application/json": {"schema": {
                        "type": "object", "required": ["url"], "properties": {"url": {"type": "string", "format": "uri"}},
                    }}}},
                    "responses": {
                        "201": {"description": "Queued", "content": {"application/json": {"schema": {"type": "object", "properties": {"document_id": {"type": "integer"}, "source_url": {"type": "string"}, "status": {"type": "string"}}}}}},
                        "400": {"description": "Invalid URL", "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Error"}}}},
                        "401": {"description": "Unauthorized", "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Error"}}}},
                        "403": {"description": "Pending approval", "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Error"}}}},
                    },
                }
            },
            "/kb/list/": {
                "get": {
                    "tags": ["Documents"],
                    "summary": "List company documents",
                    "security": [{"cookieAuth": []}],
                    "responses": {
                        "200": {"description": "Document list", "content": {"application/json": {"schema": {"type": "object", "properties": {"documents": {"type": "array", "items": {"type": "object", "properties": {"id": {"type": "integer"}, "file_name": {"type": "string"}, "file_type": {"type": "string"}, "status": {"type": "string"}, "uploaded_at": {"type": "string", "format": "date-time"}}}}}}}}},
                        "401": {"description": "Unauthorized", "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Error"}}}},
                        "403": {"description": "Pending approval", "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Error"}}}},
                    },
                }
            },
            "/kb/delete/{document_id}/": {
                "delete": {
                    "tags": ["Documents"],
                    "summary": "Delete a document and its chunks",
                    "security": [{"cookieAuth": []}],
                    "parameters": [{"name": "document_id", "in": "path", "required": True, "schema": {"type": "integer"}}],
                    "responses": {
                        "200": {"description": "Deleted", "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Message"}}}},
                        "401": {"description": "Unauthorized", "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Error"}}}},
                        "403": {"description": "Pending approval", "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Error"}}}},
                        "404": {"description": "Not found", "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Error"}}}},
                    },
                }
            },
            "/kb/replace/{document_id}/": {
                "post": {
                    "tags": ["Documents"],
                    "summary": "Replace a document file",
                    "security": [{"cookieAuth": []}],
                    "parameters": [{"name": "document_id", "in": "path", "required": True, "schema": {"type": "integer"}}],
                    "requestBody": {"required": True, "content": {"multipart/form-data": {"schema": {
                        "type": "object", "required": ["file"], "properties": {"file": {"type": "string", "format": "binary"}},
                    }}}},
                    "responses": {
                        "202": {"description": "Replacement queued", "content": {"application/json": {"schema": {"type": "object", "properties": {"document_id": {"type": "integer"}, "file_name": {"type": "string"}, "status": {"type": "string"}}}}}},
                        "400": {"description": "Invalid file or document currently processing", "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Error"}}}},
                        "401": {"description": "Unauthorized", "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Error"}}}},
                        "403": {"description": "Pending approval", "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Error"}}}},
                        "404": {"description": "Not found", "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Error"}}}},
                    },
                }
            },
            "/kb/documents/{document_id}/status/": {
                "get": {
                    "tags": ["Documents"],
                    "summary": "Get document processing status",
                    "security": [{"cookieAuth": []}],
                    "parameters": [{"name": "document_id", "in": "path", "required": True, "schema": {"type": "integer"}}],
                    "responses": {
                        "200": {"description": "Status", "content": {"application/json": {"schema": {"type": "object", "properties": {"id": {"type": "integer"}, "status": {"type": "string"}}}}}},
                        "401": {"description": "Unauthorized", "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Error"}}}},
                        "403": {"description": "Pending approval", "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Error"}}}},
                        "404": {"description": "Not found", "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Error"}}}},
                    },
                }
            },
            "/chat/": {
                "post": {
                    "tags": ["Chat"],
                    "summary": "Send a chat message",
                    "description": "Public endpoint authenticated by `api_key`. If the company has `allowed_domain` set, request Origin must match it.",
                    "security": [],
                    "requestBody": {"required": True, "content": {"application/json": {"schema": {
                        "type": "object", "required": ["api_key", "message"],
                        "properties": {
                            "api_key": {"type": "string"},
                            "conversation_id": {"type": "string", "format": "uuid", "nullable": True},
                            "message": {"type": "string", "maxLength": 1000},
                        },
                    }}}},
                    "responses": {
                        "200": {"description": "Reply", "content": {"application/json": {"schema": {"type": "object", "properties": {"conversation_id": {"type": "string", "format": "uuid"}, "reply": {"type": "string"}}}}}},
                        "400": {"description": "Bad request (empty/too long message)", "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Error"}}}},
                        "401": {"description": "Invalid API key", "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Error"}}}},
                        "403": {"description": "Not allowed (pending approval or origin not allowed)", "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Error"}}}},
                        "500": {"description": "Chat failed", "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Error"}}}},
                    },
                }
            },
            "/conversation-history/": {
                "get": {
                    "tags": ["Chat"],
                    "summary": "Get conversation history",
                    "description": "Public endpoint authenticated by `api_key`. Returns empty messages when conversation_id is missing/invalid/expired.",
                    "security": [],
                    "parameters": [
                        {"name": "api_key", "in": "query", "required": True, "schema": {"type": "string"}},
                        {"name": "conversation_id", "in": "query", "required": False, "schema": {"type": "string", "format": "uuid"}},
                    ],
                    "responses": {
                        "200": {"description": "Messages", "content": {"application/json": {"schema": {"type": "object", "properties": {"conversation_id": {"type": "string", "format": "uuid", "nullable": True}, "messages": {"type": "array", "items": {"type": "object", "properties": {"sender": {"type": "string", "enum": ["user", "bot"]}, "text": {"type": "string"}}}}}}}}},
                        "401": {"description": "Invalid API key", "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Error"}}}},
                        "403": {"description": "Pending approval", "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Error"}}}},
                    },
                }
            },
            "/widget/{api_key}.js": {
                "get": {
                    "tags": ["Widget"],
                    "summary": "Embeddable chat widget script",
                    "security": [],
                    "parameters": [{"name": "api_key", "in": "path", "required": True, "schema": {"type": "string"}}],
                    "responses": {
                        "200": {"description": "JavaScript widget", "content": {"application/javascript": {"schema": {"type": "string"}}}},
                        "404": {"description": "Invalid API key"},
                    },
                }
            },
            "/widget-demo/{api_key}/": {
                "get": {
                    "tags": ["Widget"],
                    "summary": "Widget demo page (DEBUG only)",
                    "security": [],
                    "parameters": [{"name": "api_key", "in": "path", "required": True, "schema": {"type": "string"}}],
                    "responses": {
                        "200": {"description": "Demo HTML", "content": {"text/html": {"schema": {"type": "string"}}}},
                        "404": {"description": "Not found"},
                    },
                }
            },
            "/companies/admin/companies/": {
                "get": {
                    "tags": ["Admin"],
                    "summary": "List all companies (super admin)",
                    "security": [{"cookieAuth": []}],
                    "responses": {
                        "200": {"description": "Companies", "content": {"application/json": {"schema": {"type": "object", "properties": {"companies": {"type": "array", "items": {"type": "object", "properties": {"id": {"type": "integer"}, "company_name": {"type": "string"}, "email": {"type": "string"}, "is_approved": {"type": "boolean"}, "allowed_domain": {"type": "string", "nullable": True}, "color": {"type": "string"}, "created_at": {"type": "string", "format": "date-time"}}}}}}}}},
                        "401": {"description": "Unauthorized", "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Error"}}}},
                        "403": {"description": "Not super admin", "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Error"}}}},
                    },
                }
            },
            "/companies/admin/toggle-approval/": {
                "patch": {
                    "tags": ["Admin"],
                    "summary": "Approve or unapprove a company (super admin)",
                    "security": [{"cookieAuth": []}],
                    "requestBody": {"required": True, "content": {"application/json": {"schema": {
                        "type": "object", "required": ["company_id", "is_approved"],
                        "properties": {"company_id": {"type": "integer"}, "is_approved": {"type": "boolean"}},
                    }}}},
                    "responses": {
                        "200": {"description": "Updated", "content": {"application/json": {"schema": {"type": "object", "properties": {"message": {"type": "string"}, "company_id": {"type": "integer"}, "is_approved": {"type": "boolean"}}}}}},
                        "400": {"description": "Missing/invalid fields", "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Error"}}}},
                        "401": {"description": "Unauthorized", "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Error"}}}},
                        "403": {"description": "Not super admin", "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Error"}}}},
                        "404": {"description": "Not found", "content": {"application/json": {"schema": {"$ref": "#/components/schemas/Error"}}}},
                    },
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
