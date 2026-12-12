from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import User, UserRole
from app.config import ADMIN_EMAIL
from app.repositories import SqlAlchemyRepositories
from app.security import read_access_token

# Read the access token from the Authorization: Bearer header.
bearer = HTTPBearer(auto_error=False)


# Give each API request a repository connected to its database session.
def get_repositories(db: Session = Depends(get_db)):
    return SqlAlchemyRepositories(db)


# Find the signed-in user and reject missing, invalid or inactive accounts.
def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer),
    repositories: SqlAlchemyRepositories = Depends(get_repositories)
):
    if credentials is None:
        raise HTTPException(status_code=401, detail="Authentication required")

    user_id = read_access_token(credentials.credentials)
    user = repositories.get_user(user_id)

    if user is None or not user.is_active:
        raise HTTPException(status_code=401, detail="This account is inactive or no longer exists")

    return user


# Build a dependency that allows only one specific account role.
def require_role(role: UserRole):
    def check_user_role(user: User = Depends(get_current_user)):
        if user.role != role:
            raise HTTPException(status_code=403, detail="Insufficient permissions")

        return user

    return check_user_role



def require_fleet_access(user: User = Depends(get_current_user)):
    is_admin = user.role == UserRole.ADMIN and user.email.lower() == ADMIN_EMAIL
    if user.role != UserRole.FLEET_OPERATOR and not is_admin:
        raise HTTPException(status_code=403, detail="Fleet operator or administrator access required")
    return user


def require_admin(user: User = Depends(get_current_user)):
    if user.role != UserRole.ADMIN or user.email.lower() != ADMIN_EMAIL:
        raise HTTPException(status_code=403, detail="Administrator access required")
    return user
