from fastapi import APIRouter

from app.models.enums import ExecutionProfile
from app.schemas.execution import ExecutionProfileDescriptor, ExecutionProfileListResponse


router = APIRouter(prefix="/execution-profiles", tags=["execution-profiles"])


PROFILE_ACTIONS: dict[ExecutionProfile, dict[str, bool]] = {
    ExecutionProfile.READ_ONLY_ANALYSIS: {
        "can_read_files": True,
        "can_write_files": False,
        "can_run_shell": False,
        "can_commit_changes": False,
        "can_prepare_delivery": False,
        "can_use_mcp": True,
    },
    ExecutionProfile.REPO_MODIFY: {
        "can_read_files": True,
        "can_write_files": True,
        "can_run_shell": True,
        "can_commit_changes": False,
        "can_prepare_delivery": False,
        "can_use_mcp": True,
    },
    ExecutionProfile.REPO_MODIFY_AND_COMMIT: {
        "can_read_files": True,
        "can_write_files": True,
        "can_run_shell": True,
        "can_commit_changes": True,
        "can_prepare_delivery": False,
        "can_use_mcp": True,
    },
    ExecutionProfile.DELIVERY_PREPARE: {
        "can_read_files": True,
        "can_write_files": True,
        "can_run_shell": True,
        "can_commit_changes": True,
        "can_prepare_delivery": True,
        "can_use_mcp": True,
    },
}


@router.get("", response_model=ExecutionProfileListResponse)
def list_execution_profiles() -> ExecutionProfileListResponse:
    return ExecutionProfileListResponse(
        items=[
            ExecutionProfileDescriptor(profile=profile, allowed_actions=allowed_actions)
            for profile, allowed_actions in PROFILE_ACTIONS.items()
        ]
    )
