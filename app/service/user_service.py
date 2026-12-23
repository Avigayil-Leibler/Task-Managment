from typing import List, Optional

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.enums import UserRole
from app.models import User
from app.repository import (
    comment_repository,
    project_repository,
    task_history_repository,
    task_repository,
    user_repository,
)
from app.schemas import UserCreate, UserResponse, UserUpdate

from .exceptions import (
    BusinessRuleError,
    ConflictError,
    ForbiddenError,
    NotFoundError,
)
from .mappers import user_mapper
from .security import hash_password, verify_password


# ---------------------------------------------------------------- helpers

def _get_or_404(db: Session, user_id: int) -> User:
    user = user_repository.get_by_id(db, user_id)
    if user is None:
        raise NotFoundError("User not found")
    return user


def _lock_or_404(db: Session, user_id: int) -> User:
    user = user_repository.get_for_update(db, user_id)
    if user is None:
        raise NotFoundError("User not found")
    return user


def _ensure_can_access(user_id: int, current_user: UserResponse) -> None:
    # Resource-level permission: an admin may reach any user,
    # everyone else may reach only their own record.
    # NotFoundError (404) and not 403, so a user cannot probe which ids exist.
    if current_user.role != UserRole.ADMIN and current_user.id != user_id:
        raise NotFoundError("User not found")


def _ensure_unique(
    db: Session,
    username: Optional[str] = None,
    email: Optional[str] = None,
    exclude_user_id: Optional[int] = None,
) -> None:
    # A friendly error before the database raises one. The IntegrityError catch
    # in the callers still covers two simultaneous requests racing each other.
    if username is not None:
        existing = user_repository.get_by_username(db, username)
        if existing is not None and existing.id != exclude_user_id:
            raise ConflictError("Username already exists")
    if email is not None:
        existing = user_repository.get_by_email(db, email)
        if existing is not None and existing.id != exclude_user_id:
            raise ConflictError("Email already exists")


# ------------------------------------------------------- admin-only actions
# The API restricts these with Depends (coarse, role-based permission).

def create_user(db: Session, data: UserCreate) -> UserResponse:
    _ensure_unique(db, data.username, data.email)
    password_hash = hash_password(data.password)
    user = user_mapper.to_model(data, password_hash)
    try:
        user_repository.add(db, user)
        db.commit()
    except IntegrityError:
        db.rollback()
        raise ConflictError("Username or email already exists")
    return user_mapper.to_response(user)


def list_users(db: Session, skip: int = 0, limit: int = 50) -> List[UserResponse]:
    return user_mapper.to_response_list(user_repository.list_all(db, skip, limit))


def delete_user(
    db: Session, user_id: int, current_user: UserResponse
) -> None:
    user = _lock_or_404(db, user_id)
    if user.id == current_user.id:
        raise BusinessRuleError("You cannot delete yourself")
    if project_repository.list_by_manager(db, user.id, limit=1):
        raise ConflictError(
            "This user manages projects; reassign them before deleting"
        )
    if task_repository.has_active_by_assignee(db, user.id):
        raise ConflictError(
            "This user has active tasks; reassign or release them before deleting"
        )
    try:
        # Everything recorded under the user's name goes with the user, in one
        # transaction. Completed tasks stay DONE but lose their assignee. The
        # deletion itself is not written to the history.
        comment_repository.delete_by_author(db, user.id)
        task_history_repository.delete_by_user(db, user.id)
        task_repository.unassign_done_by_assignee(db, user.id)
        user_repository.delete(db, user)  # does flush, so the error surfaces here
        db.commit()
    except IntegrityError:
        db.rollback()
        raise ConflictError("User is still referenced by other records")


# ------------------------------------------- any logged-in user, own record
# The API only requires a logged-in user. This layer decides who may touch what.

def get_user(db: Session, user_id: int, current_user: UserResponse) -> UserResponse:
    _ensure_can_access(user_id, current_user)
    return user_mapper.to_response(_get_or_404(db, user_id))


def update_user(
    db: Session, user_id: int, data: UserUpdate, current_user: UserResponse
) -> UserResponse:
    _ensure_can_access(user_id, current_user)
    user = _lock_or_404(db, user_id)
    is_admin = current_user.role == UserRole.ADMIN
    changes = data.model_dump(exclude_unset=True)

    _ensure_unique(
        db, changes.get("username"), changes.get("email"), exclude_user_id=user.id
    )

    # An admin may promote or demote any OTHER user. Nobody else may change a role.
    new_role = changes.get("role")
    if new_role is not None and new_role != user.role:
        if not is_admin:
            # without this check anyone could promote themselves to admin
            raise ForbiddenError("Only an admin can change a role")
        if user.id == current_user.id:
            raise BusinessRuleError("You cannot change your own role")
        if user.role == UserRole.ADMIN and project_repository.list_by_manager(
            db, user.id, limit=1
        ):
            raise ConflictError(
                "This user manages projects; reassign them before changing the role"
            )
        if user.role == UserRole.DEVELOPER and task_repository.has_active_by_assignee(
            db, user.id
        ):
            # tasks may only be held by a developer, so the role cannot change
            # while any task assigned to this user is not DONE
            raise ConflictError(
                "This user has active tasks; reassign or release them "
                "before changing the role"
            )

    new_password_hash = None
    if changes.get("password") is not None:
        # Everyone may change only their own password; an admin may not
        # change or reset someone else's. 403: the admin can see the user,
        # but this specific action is not allowed.
        if user.id != current_user.id:
            raise ForbiddenError("You can only change your own password")
        # and it requires proving you know the current one
        current_password = changes.get("current_password")
        if current_password is None:
            raise BusinessRuleError(
                "Current password is required to change your password"
            )
        if not verify_password(current_password, user.password_hash):
            raise BusinessRuleError("Current password is incorrect")
        # hash first: if the new password is rejected, nothing was modified yet
        new_password_hash = hash_password(changes["password"])

    user_mapper.apply_changes(user, data)
    if new_password_hash is not None:
        user.password_hash = new_password_hash

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise ConflictError("Username or email already exists")
    return user_mapper.to_response(user)
