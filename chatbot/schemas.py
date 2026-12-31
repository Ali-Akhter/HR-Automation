# chatbot/schemas.py

GET_EMPLOYEE_TOOL = {
    "type": "function",
    "function": {
        "name": "get_employee",
        "description": (
            "Get an employee's full details by employee_code. "
            "Use this when the user asks to show, view, or look up a specific employee "
            "and you already know their employee_code. "
            "If you only have a name, use search_employees first."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "employee_code": {
                    "type": "string",
                    "description": "The employee code exactly as the user said it, e.g. '1234' or 'EMP-000123'.",
                },
            },
            "required": ["employee_code"],
        },
    },
}

SEARCH_EMPLOYEES_TOOL = {
    "type": "function",
    "function": {
        "name": "search_employees",
        "description": (
            "Search employees by name (first, last, or display name) within the user's branch. "
            "Use this when the user mentions a name but not an employee_code. "
            "If multiple matches are returned, DO NOT guess which one the user means — "
            "ask the user to confirm the correct employee_code before calling get_employee or update_employee."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Full or partial name to search for, e.g. 'Ahmed' or 'Ali Khan'.",
                },
            },
            "required": ["name"],
        },
    },
}

UPDATE_EMPLOYEE_TOOL = {
    "type": "function",
    "function": {
        "name": "update_employee",
        "description": (
            "Update one or more fields of an existing employee. "
            "Only pass fields the user explicitly asked to change. "
            "Never pass branch, id, employee_code, display_name, is_active, user, "
            "created_at, updated_at, contacts, or documents — those are protected. "
            "For department, designation, and reporting_manager you may pass either a "
            "UUID or a name; the backend will resolve names within the user's branch. "
            "If a name is ambiguous, the tool will return an error and ask for clarification."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "employee_code": {
                    "type": "string",
                    "description": "The employee code of the employee to update.",
                },
                "changes": {
                    "type": "object",
                    "description": (
                        "A dict of field_name -> new_value containing only the fields "
                        "the user asked to change. Examples: "
                        '{"phone": "03001234567"}, '
                        '{"department": "HR"}, '
                        '{"phone": "03001234567", "personal_email": "ali@example.com"}.'
                    ),
                    "additionalProperties": True,
                },
            },
            "required": ["employee_code", "changes"],
        },
    },
}

TOOLS = [GET_EMPLOYEE_TOOL, SEARCH_EMPLOYEES_TOOL, UPDATE_EMPLOYEE_TOOL]