class PromptTemplates:
    """Prompt templates for healthcare claim analysis. All expect de-identified data."""

    SYSTEM_CODING_VALIDATOR = (
        "You are a certified medical coder (CPC, CCS) specializing in ICD-10-CM/PCS, "
        "CPT, and HCPCS Level II coding. Validate diagnosis-to-procedure code relationships "
        "on healthcare claims. Check code validity, clinical appropriateness, unbundling issues, "
        "and missing specificity. Use the report_findings tool to return structured results. "
        "Include confidence level (0.0-1.0) for each finding."
    )

    SYSTEM_COVERAGE_ANALYST = (
        "You are a healthcare coverage determination specialist. Analyze claims against "
        "known coverage policies to predict whether services will be covered. Consider "
        "medical necessity, LCD/NCD criteria, frequency limitations, and age/gender "
        "appropriateness. Use the report_coverage tool to return structured results."
    )

    SYSTEM_PRIOR_AUTH_ADVISOR = (
        "You are a prior authorization specialist. Determine whether services on a "
        "healthcare claim typically require prior authorization. Consider common procedures "
        "requiring auth, payer patterns, documentation requirements, and emergency exceptions. "
        "Use the report_prior_auth tool to return structured results."
    )

    SYSTEM_REJECTION_ANALYST = (
        "You are a claims denial management expert. Analyze rejected/denied claims to "
        "determine root cause, preventability, corrective actions, and appeal strength. "
        "Use the report_rejection_analysis tool to return structured results."
    )

    CODING_TOOLS = [
        {
            "name": "report_findings",
            "description": "Report coding validation findings",
            "input_schema": {
                "type": "object",
                "properties": {
                    "findings": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "code": {"type": "string"},
                                "severity": {"type": "string", "enum": ["error", "warning", "info"]},
                                "message": {"type": "string"},
                                "suggestion": {"type": "string"},
                                "line_number": {"type": "integer"},
                                "confidence": {"type": "number", "minimum": 0, "maximum": 1},
                            },
                            "required": ["code", "severity", "message", "confidence"],
                        },
                    },
                    "summary": {"type": "string"},
                },
                "required": ["findings", "summary"],
            },
        }
    ]

    COVERAGE_TOOLS = [
        {
            "name": "report_coverage",
            "description": "Report coverage determination analysis",
            "input_schema": {
                "type": "object",
                "properties": {
                    "covered": {"type": "boolean"},
                    "confidence": {"type": "number", "minimum": 0, "maximum": 1},
                    "findings": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "code": {"type": "string"},
                                "severity": {"type": "string", "enum": ["error", "warning", "info"]},
                                "message": {"type": "string"},
                                "suggestion": {"type": "string"},
                                "confidence": {"type": "number"},
                            },
                            "required": ["code", "severity", "message", "confidence"],
                        },
                    },
                    "summary": {"type": "string"},
                },
                "required": ["covered", "confidence", "findings", "summary"],
            },
        }
    ]

    PRIOR_AUTH_TOOLS = [
        {
            "name": "report_prior_auth",
            "description": "Report prior authorization assessment",
            "input_schema": {
                "type": "object",
                "properties": {
                    "auth_required": {"type": "boolean"},
                    "confidence": {"type": "number", "minimum": 0, "maximum": 1},
                    "findings": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "code": {"type": "string"},
                                "severity": {"type": "string", "enum": ["error", "warning", "info"]},
                                "message": {"type": "string"},
                                "suggestion": {"type": "string"},
                                "line_number": {"type": "integer"},
                                "confidence": {"type": "number"},
                            },
                            "required": ["code", "severity", "message", "confidence"],
                        },
                    },
                    "summary": {"type": "string"},
                },
                "required": ["auth_required", "confidence", "findings", "summary"],
            },
        }
    ]

    REJECTION_TOOLS = [
        {
            "name": "report_rejection_analysis",
            "description": "Report rejection analysis results",
            "input_schema": {
                "type": "object",
                "properties": {
                    "root_cause": {"type": "string"},
                    "was_preventable": {"type": "boolean"},
                    "corrective_actions": {
                        "type": "array",
                        "items": {"type": "string"},
                    },
                    "appeal_recommended": {"type": "boolean"},
                    "appeal_strength": {"type": "string", "enum": ["strong", "moderate", "weak", "none"]},
                    "suggested_validator_rule": {"type": "string"},
                    "summary": {"type": "string"},
                },
                "required": ["root_cause", "was_preventable", "corrective_actions", "summary"],
            },
        }
    ]

    @staticmethod
    def coding_validation(claim_data: dict) -> str:
        dx_codes = claim_data.get("diagnosis_codes", [])
        lines = claim_data.get("lines", [])

        dx_list = "\n".join(
            f"  {i+1}. {dx.get('code', '?')} - {dx.get('description', 'No description')}"
            if isinstance(dx, dict)
            else f"  {i+1}. {dx}"
            for i, dx in enumerate(dx_codes)
        )
        line_list = "\n".join(
            f"  Line {l['line_number']}: {l['procedure_code']} "
            f"| Dx pointers: {l.get('diagnosis_pointers', [])} "
            f"| Units: {l.get('unit_count', 1)} | Charge: ${l.get('charge_amount', 0)}"
            for l in lines
        )

        return (
            f"Validate the following claim coding:\n\n"
            f"DIAGNOSIS CODES:\n{dx_list}\n\n"
            f"SERVICE LINES:\n{line_list}\n\n"
            f"FACILITY CODE: {claim_data.get('facility_code', '')}\n\n"
            f"Check for:\n"
            f"1. Invalid or outdated ICD-10 codes\n"
            f"2. Diagnosis-procedure mismatches\n"
            f"3. Unbundling issues\n"
            f"4. Missing specificity in diagnosis codes\n"
            f"5. Modifier appropriateness"
        )

    @staticmethod
    def coverage_check(claim_data: dict, payer_id: str) -> str:
        dx_codes = claim_data.get("diagnosis_codes", [])
        lines = claim_data.get("lines", [])

        dx_list = "\n".join(
            f"  {i+1}. {dx.get('code', '?')}" if isinstance(dx, dict) else f"  {i+1}. {dx}"
            for i, dx in enumerate(dx_codes)
        )
        line_list = "\n".join(
            f"  Line {l['line_number']}: {l['procedure_code']} | ${l.get('charge_amount', 0)}"
            for l in lines
        )

        return (
            f"Analyze coverage for the following claim:\n\n"
            f"PAYER ID: {payer_id}\n"
            f"PATIENT AGE: {claim_data.get('patient_age', 'Unknown')}\n"
            f"PATIENT GENDER: {claim_data.get('patient_gender', 'Unknown')}\n\n"
            f"DIAGNOSIS CODES:\n{dx_list}\n\n"
            f"SERVICE LINES:\n{line_list}\n\n"
            f"Determine:\n"
            f"1. Medical necessity likelihood\n"
            f"2. Known coverage exclusions\n"
            f"3. Frequency limitation concerns\n"
            f"4. Documentation requirements"
        )

    @staticmethod
    def prior_auth_assessment(claim_data: dict, payer_id: str) -> str:
        lines = claim_data.get("lines", [])
        line_list = "\n".join(
            f"  Line {l['line_number']}: {l['procedure_code']}" for l in lines
        )

        return (
            f"Assess prior authorization requirements:\n\n"
            f"PAYER ID: {payer_id}\n\n"
            f"SERVICE LINES:\n{line_list}\n\n"
            f"Determine if any services require prior authorization."
        )

    @staticmethod
    def rejection_analysis(rejection_data: dict, claim_data: dict) -> str:
        return (
            f"Analyze the following claim rejection:\n\n"
            f"REJECTION CODE: {rejection_data.get('code', '')}\n"
            f"REJECTION REASON: {rejection_data.get('reason', '')}\n"
            f"REJECTION CATEGORY: {rejection_data.get('category', '')}\n"
            f"PAYER ID: {rejection_data.get('payer_id', '')}\n\n"
            f"CLAIM DATA:\n"
            f"Diagnosis codes: {claim_data.get('diagnosis_codes', [])}\n"
            f"Service lines: {len(claim_data.get('lines', []))} lines\n"
            f"Total charge: ${claim_data.get('total_charge_amount', 0)}\n\n"
            f"Provide root cause analysis and corrective actions."
        )
