from fastapi import APIRouter, HTTPException, status
from pathlib import Path

from app.core.config import settings

router = APIRouter(
    prefix="/templates"
)

# Map state → template file
TEMPLATE_MAP = {
    "telangana": "telangana_template.txt",
    "andhra_pradesh": "andhra_pradesh_template.txt"
}

TEMPLATE_DIR = Path("app/templates")


@router.get("/{state}")
async def get_template(state: str):

    state_key = state.lower()

    # Validate allowed states
    if state_key not in settings.allowed_states_list:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid state"
        )

    # Validate template mapping
    template_file = TEMPLATE_MAP.get(state_key)

    if not template_file:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Template not configured for this state"
        )

    file_path = TEMPLATE_DIR / template_file

    # Check file existence
    if not file_path.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Template file not found"
        )

    try:
        content = file_path.read_text(encoding="utf-8")
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to read template file"
        )

    return {
        "state": state_key,
        "template_file": template_file,
        "template_content": content
    }