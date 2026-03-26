import httpx
import time


# ==========================================================
# GLOBAL CONFIG
# ==========================================================

API_TIMEOUT = 30

DEFAULT_HEADERS = {
    "Authorization": "Bearer DEMO_API_KEY"
}


# ==========================================================
# GENERIC API CALL
# ==========================================================

async def call_external_api(url, payload, headers=None):

    start_time = time.time()

    try:
        async with httpx.AsyncClient(timeout=API_TIMEOUT) as client:

            response = await client.post(
                url,
                json=payload,
                headers=headers or DEFAULT_HEADERS
            )

        response_time = int((time.time() - start_time) * 1000)

        return {
            "status_code": response.status_code,
            "data": response.json(),
            "response_time_ms": response_time,
        }

    except Exception:
        # DEV FALLBACK
        return {
            "status_code": 200,
            "response_time_ms": 0,
            "data": {
                "dev_mode": True,
                "message": "External API unavailable — using dev fallback"
            },
        }


# ==========================================================
# OWNERSHIP — DHARANI / MEEBHOOMI
# ==========================================================

async def fetch_dharani_ownership(property_obj):

    url = "https://api-provider.example/dharani/ownership"

    payload = {
        "survey_number": property_obj.survey_number,
        "district": property_obj.district,
        "state": property_obj.state,
    }

    return await call_external_api(url, payload)


# ==========================================================
# ENCUMBRANCE — IGRS
# ==========================================================

async def fetch_igrs_ec(property_obj):

    url = "https://api-provider.example/igrs/ec"

    payload = {
        "survey_number": property_obj.survey_number,
        "district": property_obj.district,
    }

    return await call_external_api(url, payload)


# ==========================================================
# RERA VERIFICATION
# ==========================================================

async def fetch_rera_details(rera_number):

    url = "https://api-provider.example/rera/project"

    payload = {
        "rera_number": rera_number
    }

    response = await call_external_api(url, payload)

    data = response.get("data") or {}

    # DEV SAFE DEFAULTS
    data.setdefault("rera_number", rera_number)
    data.setdefault("builder_name", "DEV_BUILDER")
    data.setdefault("project_name", "DEV_PROJECT")
    data.setdefault("status", "ACTIVE")
    data.setdefault("violations", 0)
    data.setdefault("complaints", 0)
    data.setdefault("total_units", 100)
    data.setdefault("sold_units", 30)
    data.setdefault("available_units", 70)
    data.setdefault("project_area", 50000)

    response["data"] = data

    return response


# ==========================================================
# MUNICIPAL APPROVAL
# ==========================================================

async def fetch_municipal_approval(property_obj):

    url = "https://api-provider.example/municipal/approval"

    payload = {
        "survey_number": property_obj.survey_number,
        "district": property_obj.district,
        "state": property_obj.state,
        "pincode": property_obj.pincode,
    }

    return await call_external_api(url, payload)


# ==========================================================
# ELECTRICITY CONNECTION
# ==========================================================

async def fetch_electricity_details(property_obj):

    url = "https://api-provider.example/utilities/electricity"

    payload = {
        "property_id": str(property_obj.id),
        "survey_number": property_obj.survey_number,
        "district": property_obj.district,
        "state": property_obj.state,
    }

    return await call_external_api(url, payload)


# ==========================================================
# WATER CONNECTION
# ==========================================================

async def fetch_water_connection(property_obj):

    url = "https://api-provider.example/utilities/water"

    payload = {
        "property_id": str(property_obj.id),
        "survey_number": property_obj.survey_number,
        "district": property_obj.district,
        "state": property_obj.state,
    }

    return await call_external_api(url, payload)