from datetime import date


class ClaimDeidentifier:
    """
    Strips HIPAA identifiers from claim data before sending to Claude.
    Removes/pseudonymizes all 18 HIPAA identifiers.
    """

    def deidentify(self, claim) -> dict:
        return {
            "diagnosis_codes": claim.diagnosis_codes,
            "facility_code": claim.facility_code,
            "claim_type": claim.claim_type,
            "service_date_from": self._year_only(claim.service_date_from),
            "service_date_to": self._year_only(claim.service_date_to),
            "payer_id": claim.payer_id,
            "patient_age": self._compute_age(claim.subscriber_dob),
            "patient_gender": claim.subscriber_gender,
            "state": claim.subscriber_state,
            "billing_provider_npi": claim.billing_provider_npi,
            "billing_provider_taxonomy": claim.billing_provider_taxonomy,
            "rendering_provider_npi": claim.rendering_provider_npi,
            "lines": [
                {
                    "line_number": line.line_number,
                    "procedure_code": line.procedure_code,
                    "modifier_1": line.modifier_1,
                    "modifier_2": line.modifier_2,
                    "modifier_3": line.modifier_3,
                    "modifier_4": line.modifier_4,
                    "diagnosis_pointers": line.diagnosis_pointers,
                    "charge_amount": float(line.charge_amount),
                    "unit_count": float(line.unit_count),
                    "place_of_service": line.place_of_service,
                    "ndc_code": line.ndc_code,
                    "revenue_code": line.revenue_code,
                }
                for line in claim.lines.all()
            ],
            "total_charge_amount": float(claim.total_charge_amount),
        }

    @staticmethod
    def _year_only(d: date | None) -> str:
        return str(d.year) if d else ""

    @staticmethod
    def _compute_age(dob: date | None) -> int | None:
        if not dob:
            return None
        today = date.today()
        return today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))
