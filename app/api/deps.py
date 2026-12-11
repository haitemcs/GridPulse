from typing import Annotated

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import User, UserRole
from app.repositories import SqlAlchemyRepositories
from app.security import read_access_token

bearer = HTTPBearer(auto_error=False)


def get_repositories(db: Annotated[Session, Depends(get_db)]) -> SqlAlchemyRepositories:
    return SqlAlchemyRepositories(db)


def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
    repositories: Annotated[SqlAlchemyRepositories, Depends(get_repositories)],
) -> User:
    if credentials is None:
        raise HTTPException(status_code=401, detail="Authentication required")
    user = repositories.get_user(read_access_token(credentials.credentials))
    if user is None:
        raise HTTPException(status_code=401, detail="User no longer exists")
    return user


def require_role(role: UserRole):
    def dependency(user: Annotated[User, Depends(get_current_user)]) -> User:
        if user.role != role:
            raise HTTPException(status_code=403, detail="Insufficient permissions")
        return user
    return dependency
