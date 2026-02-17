import json
from datetime import date
from decimal import Decimal


class DecimalEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, Decimal):
            return float(obj)
        if isinstance(obj, date):
            return obj.strftime("%Y%m%d")
        return super().default(obj)


class ClaimToClaimMDSerializer:
    """Converts Claim model instances to ClaimMD JSON format."""

    def serialize_batch(self, claims) -> str:
        claim_list = [self.serialize_one(claim) for claim in claims]
        return json.dumps({"claims": claim_list}, cls=DecimalEncoder)

    def serialize_one(self, claim) -> dict:
        lines = []
        for line in claim.lines.all():
            line_data = {
                "procedureCode": line.procedure_code,
                "chargeAmount": float(line.charge_amount),
                "unitCount": float(line.unit_count),
                "serviceDateFrom": line.service_date_from.strftime("%Y%m%d"),
                "placeOfService": line.place_of_service,
                "diagnosisPointers": line.diagnosis_pointers,
            }
            if line.modifier_1:
                line_data["modifier1"] = line.modifier_1
            if line.modifier_2:
                line_data["modifier2"] = line.modifier_2
            if line.ndc_code:
                line_data["ndcCode"] = line.ndc_code
            if line.revenue_code:
                line_data["revenueCode"] = line.revenue_code
            if line.rendering_provider_npi:
                line_data["renderingProviderNPI"] = line.rendering_provider_npi
            lines.append(line_data)

        dx_codes = []
        for dx in (claim.diagnosis_codes or []):
            code = dx.get("code", "") if isinstance(dx, dict) else dx
            dx_codes.append(code)

        return {
            "patientControlNumber": claim.patient_control_number,
            "claimType": claim.claim_type,
            "subscriberID": claim.subscriber_id,
            "subscriberFirstName": claim.subscriber_first_name,
            "subscriberLastName": claim.subscriber_last_name,
            "subscriberDOB": claim.subscriber_dob.strftime("%Y%m%d"),
            "subscriberGender": claim.subscriber_gender,
            "payerID": claim.payer_id,
            "billingProviderNPI": claim.billing_provider_npi,
            "billingProviderTaxID": claim.billing_provider_tax_id,
            "billingProviderName": claim.billing_provider_name,
            "totalChargeAmount": float(claim.total_charge_amount),
            "serviceDateFrom": claim.service_date_from.strftime("%Y%m%d"),
            "serviceDateTo": claim.service_date_to.strftime("%Y%m%d"),
            "diagnosisCodes": dx_codes,
            "facilityCode": claim.facility_code,
            "serviceLines": lines,
        }
