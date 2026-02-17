import json
import logging
import os
import re
import sys

# Setup Django before importing any Django modules
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.development")

# Add project root to path
project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

import django
django.setup()

from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Resource, TextContent, Tool

logger = logging.getLogger(__name__)

app = Server("claim-analyzer")


# ICD-10-CM pattern
ICD10_CM_PATTERN = re.compile(r"^[A-TV-Z]\d{2}(\.\d{1,4})?$", re.IGNORECASE)


def _luhn_check_npi(npi: str) -> bool:
    """Validate NPI using Luhn algorithm with 80840 prefix."""
    if not npi or len(npi) != 10 or not npi.isdigit():
        return False
    prefixed = "80840" + npi
    digits = [int(d) for d in prefixed]
    odd_digits = digits[-1::-2]
    even_digits = digits[-2::-2]
    total = sum(odd_digits)
    for d in even_digits:
        total += sum(divmod(d * 2, 10))
    return total % 10 == 0


@app.list_tools()
async def list_tools():
    return [
        Tool(
            name="validate_claim",
            description="Run the validation pipeline on claim JSON data. Returns validation findings including errors, warnings, and suggestions.",
            inputSchema={
                "type": "object",
                "properties": {
                    "claim_data": {
                        "type": "object",
                        "description": "Claim data in JSON format with fields: diagnosis_codes, procedure_codes, billing_provider_npi, subscriber_id, payer_id, etc.",
                    },
                    "include_ai": {
                        "type": "boolean",
                        "description": "Whether to include AI-powered validation (requires CLAUDE_API_KEY)",
                        "default": True,
                    },
                },
                "required": ["claim_data"],
            },
        ),
        Tool(
            name="lookup_icd10",
            description="Validate an ICD-10 code format. Checks if the code matches ICD-10-CM pattern.",
            inputSchema={
                "type": "object",
                "properties": {
                    "code": {
                        "type": "string",
                        "description": "ICD-10-CM code to validate (e.g., M54.5, J06.9)",
                    },
                },
                "required": ["code"],
            },
        ),
        Tool(
            name="lookup_npi",
            description="Validate an NPI number using the Luhn check-digit algorithm.",
            inputSchema={
                "type": "object",
                "properties": {
                    "npi": {
                        "type": "string",
                        "description": "10-digit NPI number to validate",
                    },
                },
                "required": ["npi"],
            },
        ),
        Tool(
            name="analyze_rejection",
            description="Analyze a claim rejection code and provide explanation and corrective actions.",
            inputSchema={
                "type": "object",
                "properties": {
                    "rejection_code": {
                        "type": "string",
                        "description": "The rejection/denial reason code (CARC code)",
                    },
                    "rejection_reason": {
                        "type": "string",
                        "description": "Text description of the rejection reason",
                    },
                    "payer_id": {
                        "type": "string",
                        "description": "Payer ID for payer-specific guidance",
                    },
                },
                "required": ["rejection_code"],
            },
        ),
        Tool(
            name="get_rejection_stats",
            description="Get rejection rate statistics from the database.",
            inputSchema={
                "type": "object",
                "properties": {
                    "days": {
                        "type": "integer",
                        "description": "Number of days to look back (default: 30)",
                        "default": 30,
                    },
                },
            },
        ),
        Tool(
            name="list_validators",
            description="List all configured validators in the validation pipeline.",
            inputSchema={
                "type": "object",
                "properties": {},
            },
        ),
        Tool(
            name="check_eligibility",
            description="Check patient eligibility with a payer (requires CLAIMMD_ACCOUNT_KEY).",
            inputSchema={
                "type": "object",
                "properties": {
                    "subscriber_id": {"type": "string"},
                    "subscriber_first_name": {"type": "string"},
                    "subscriber_last_name": {"type": "string"},
                    "subscriber_dob": {"type": "string", "description": "YYYYMMDD format"},
                    "payer_id": {"type": "string"},
                    "provider_npi": {"type": "string"},
                    "service_date": {"type": "string", "description": "YYYYMMDD format"},
                },
                "required": [
                    "subscriber_id",
                    "subscriber_first_name",
                    "subscriber_last_name",
                    "subscriber_dob",
                    "payer_id",
                    "provider_npi",
                ],
            },
        ),
    ]


@app.call_tool()
async def call_tool(name: str, arguments: dict):
    if name == "validate_claim":
        return await _handle_validate_claim(arguments)
    elif name == "lookup_icd10":
        return await _handle_lookup_icd10(arguments)
    elif name == "lookup_npi":
        return await _handle_lookup_npi(arguments)
    elif name == "analyze_rejection":
        return await _handle_analyze_rejection(arguments)
    elif name == "get_rejection_stats":
        return await _handle_get_rejection_stats(arguments)
    elif name == "list_validators":
        return await _handle_list_validators(arguments)
    elif name == "check_eligibility":
        return await _handle_check_eligibility(arguments)
    else:
        return [TextContent(type="text", text=f"Unknown tool: {name}")]


async def _handle_validate_claim(arguments: dict):
    """Run validation pipeline on provided claim data."""
    claim_data = arguments.get("claim_data", {})

    findings = []

    # NPI check
    npi = claim_data.get("billing_provider_npi", "")
    if npi and not _luhn_check_npi(npi):
        findings.append({
            "code": "NPI_CHECKDIGIT_FAIL",
            "severity": "error",
            "message": f"NPI '{npi}' fails Luhn check-digit validation",
        })

    # ICD-10 format check
    for i, dx in enumerate(claim_data.get("diagnosis_codes", [])):
        code = dx.get("code", "") if isinstance(dx, dict) else dx
        if code and not ICD10_CM_PATTERN.match(code):
            findings.append({
                "code": "ICD10_FORMAT_INVALID",
                "severity": "error",
                "message": f"Diagnosis code '{code}' does not match ICD-10-CM format",
            })

    # Subscriber ID check
    sub_id = claim_data.get("subscriber_id", "")
    if not sub_id or len(sub_id.strip()) < 3:
        findings.append({
            "code": "SUBSCRIBER_ID_INVALID",
            "severity": "error",
            "message": "Subscriber/Member ID is missing or too short",
        })

    is_valid = not any(f["severity"] == "error" for f in findings)

    result = {
        "is_valid": is_valid,
        "total_errors": sum(1 for f in findings if f["severity"] == "error"),
        "total_warnings": sum(1 for f in findings if f["severity"] == "warning"),
        "findings": findings,
    }

    return [TextContent(type="text", text=json.dumps(result, indent=2))]


async def _handle_lookup_icd10(arguments: dict):
    code = arguments.get("code", "")
    is_valid = bool(ICD10_CM_PATTERN.match(code))

    result = {
        "code": code,
        "format_valid": is_valid,
        "pattern": "ICD-10-CM: Letter(A-T,V-Z) + 2 digits + optional(.1-4 chars)",
    }

    if not is_valid:
        result["error"] = f"'{code}' does not match ICD-10-CM format"

    return [TextContent(type="text", text=json.dumps(result, indent=2))]


async def _handle_lookup_npi(arguments: dict):
    npi = arguments.get("npi", "")
    is_valid = _luhn_check_npi(npi)

    result = {
        "npi": npi,
        "valid": is_valid,
        "format_valid": len(npi) == 10 and npi.isdigit(),
        "luhn_valid": is_valid,
    }

    if not is_valid:
        if len(npi) != 10 or not npi.isdigit():
            result["error"] = "NPI must be exactly 10 digits"
        else:
            result["error"] = "NPI fails Luhn check-digit validation"
        result["suggestion"] = "Verify at https://npiregistry.cms.hhs.gov/"

    return [TextContent(type="text", text=json.dumps(result, indent=2))]


async def _handle_analyze_rejection(arguments: dict):
    """Provide analysis of a rejection code."""
    code = arguments.get("rejection_code", "")
    reason = arguments.get("rejection_reason", "")

    # Common CARC code explanations
    carc_codes = {
        "1": {"category": "DEMOGRAPHICS", "description": "Deductible Amount", "action": "Verify patient responsibility and deductible status"},
        "2": {"category": "DEMOGRAPHICS", "description": "Coinsurance Amount", "action": "Verify coinsurance percentage and patient responsibility"},
        "4": {"category": "AUTHORIZATION", "description": "The procedure code is inconsistent with the modifier used", "action": "Review modifier usage and correct"},
        "16": {"category": "CODING", "description": "Claim/service lacks information needed for adjudication", "action": "Submit with additional documentation"},
        "18": {"category": "DUPLICATE", "description": "Exact duplicate claim/service", "action": "Verify this is not a duplicate submission"},
        "29": {"category": "TIMELY_FILING", "description": "The time limit for filing has expired", "action": "Check payer filing deadline; appeal if timely"},
        "31": {"category": "ELIGIBILITY", "description": "Patient cannot be identified as our insured", "action": "Verify subscriber ID and demographics with payer"},
        "50": {"category": "PROVIDER", "description": "These are non-covered services because this is not deemed a medical necessity", "action": "Review diagnosis codes; appeal with clinical documentation"},
        "96": {"category": "CODING", "description": "Non-covered charge(s)", "action": "Review coverage policy for this procedure/diagnosis combination"},
        "97": {"category": "CODING", "description": "Benefit included in another service/procedure", "action": "Review bundling rules; use appropriate modifier if unbundling is valid"},
    }

    info = carc_codes.get(code, {
        "category": "OTHER",
        "description": reason or "Unknown rejection code",
        "action": "Review the rejection reason and contact the payer for clarification",
    })

    result = {
        "rejection_code": code,
        "category": info["category"],
        "description": info["description"],
        "corrective_action": info["action"],
        "original_reason": reason,
    }

    return [TextContent(type="text", text=json.dumps(result, indent=2))]


async def _handle_get_rejection_stats(arguments: dict):
    days = arguments.get("days", 30)
    try:
        from claim_analyzer.services.analytics_service import AnalyticsService
        service = AnalyticsService()
        result = service.get_rejection_summary(days)
        # Convert non-serializable types
        for item in result.get("by_category", []):
            for k, v in item.items():
                if hasattr(v, "isoformat"):
                    item[k] = v.isoformat()
        return [TextContent(type="text", text=json.dumps(result, indent=2, default=str))]
    except Exception as exc:
        return [TextContent(type="text", text=json.dumps({"error": str(exc)}))]


async def _handle_list_validators(arguments: dict):
    from claim_analyzer.conf import app_settings

    result = {
        "rule_based_validators": app_settings.VALIDATION_PIPELINE,
        "ai_validators": app_settings.AI_VALIDATION_PIPELINE,
        "note": "AI validators require CLAUDE_API_KEY to be set",
    }

    return [TextContent(type="text", text=json.dumps(result, indent=2))]


async def _handle_check_eligibility(arguments: dict):
    from claim_analyzer.conf import app_settings

    if not app_settings.CLAIMMD_ACCOUNT_KEY:
        return [TextContent(
            type="text",
            text=json.dumps({"error": "CLAIMMD_ACCOUNT_KEY not configured. Set it in .env file."}),
        )]

    try:
        from claim_analyzer.integrations.claimmd.client import ClaimMDClient
        client = ClaimMDClient()
        result = client.check_eligibility(arguments)
        return [TextContent(type="text", text=json.dumps(result, indent=2, default=str))]
    except Exception as exc:
        return [TextContent(type="text", text=json.dumps({"error": str(exc)}))]


@app.list_resources()
async def list_resources():
    return [
        Resource(
            uri="claim://schema",
            name="Claim Input Schema",
            description="JSON schema for claim data input format",
            mimeType="application/json",
        ),
        Resource(
            uri="claim://validators",
            name="Available Validators",
            description="List of all validators in the pipeline",
            mimeType="application/json",
        ),
        Resource(
            uri="claim://rejection-codes",
            name="Common Rejection Codes",
            description="Common CARC rejection codes and their meanings",
            mimeType="application/json",
        ),
    ]


@app.read_resource()
async def read_resource(uri: str):
    if uri == "claim://schema":
        schema = {
            "type": "object",
            "properties": {
                "patient_control_number": {"type": "string"},
                "subscriber_id": {"type": "string"},
                "subscriber_first_name": {"type": "string"},
                "subscriber_last_name": {"type": "string"},
                "subscriber_dob": {"type": "string", "format": "date"},
                "subscriber_gender": {"type": "string", "enum": ["M", "F", "U"]},
                "payer_id": {"type": "string"},
                "billing_provider_npi": {"type": "string", "pattern": "^\\d{10}$"},
                "billing_provider_tax_id": {"type": "string"},
                "billing_provider_name": {"type": "string"},
                "total_charge_amount": {"type": "number"},
                "service_date_from": {"type": "string", "format": "date"},
                "service_date_to": {"type": "string", "format": "date"},
                "diagnosis_codes": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "code": {"type": "string"},
                            "description": {"type": "string"},
                        },
                    },
                },
                "lines": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "line_number": {"type": "integer"},
                            "procedure_code": {"type": "string"},
                            "charge_amount": {"type": "number"},
                            "unit_count": {"type": "number"},
                            "diagnosis_pointers": {"type": "array", "items": {"type": "integer"}},
                        },
                    },
                },
            },
            "required": [
                "patient_control_number", "subscriber_id", "payer_id",
                "billing_provider_npi", "total_charge_amount",
                "service_date_from", "diagnosis_codes",
            ],
        }
        return json.dumps(schema, indent=2)

    elif uri == "claim://validators":
        from claim_analyzer.conf import app_settings
        return json.dumps({
            "rule_based": app_settings.VALIDATION_PIPELINE,
            "ai_powered": app_settings.AI_VALIDATION_PIPELINE,
        }, indent=2)

    elif uri == "claim://rejection-codes":
        codes = {
            "1": "Deductible Amount",
            "2": "Coinsurance Amount",
            "4": "Procedure code inconsistent with modifier",
            "16": "Claim lacks information for adjudication",
            "18": "Exact duplicate claim",
            "29": "Time limit for filing expired",
            "31": "Patient cannot be identified as insured",
            "50": "Non-covered - not deemed medical necessity",
            "96": "Non-covered charge(s)",
            "97": "Benefit included in another service/procedure",
        }
        return json.dumps(codes, indent=2)

    return json.dumps({"error": f"Unknown resource: {uri}"})


def main():
    import asyncio
    asyncio.run(stdio_server(app))


if __name__ == "__main__":
    main()
