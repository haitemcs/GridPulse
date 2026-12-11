from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import User, UserRole
from app.repositories import SqlAlchemyRepositories
from app.security import read_access_token

bearer = HTTPBearer(auto_error=False)


def get_repositories(db: Session = Depends(get_db)):
    return SqlAlchemyRepositories(db)


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer),
    repositories: SqlAlchemyRepositories = Depends(get_repositories)
):
    if credentials is None:
        raise HTTPException(status_code=401, detail="Authentication required")

    user_id = read_access_token(credentials.credentials)
    user = repositories.get_user(user_id)

    if user is None:
        raise HTTPException(status_code=401, detail="User no longer exists")

    return user


def require_role(role: UserRole):
    def check_user_role(user: User = Depends(get_current_user)):
        if user.role != role:
            raise HTTPException(status_code=403, detail="Insufficient permissions")

        return user

    return check_user_role
