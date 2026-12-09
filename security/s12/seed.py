import json

from sqlalchemy import select

from club_service.core.security import hash_password
from club_service.domain.enums import UserRole
from club_service.infrastructure.database import get_session_factory
from club_service.infrastructure.models import User


with get_session_factory()() as session:
    users = {}
    for role in [UserRole.CLIENT, UserRole.EMPLOYEE, UserRole.ADMIN]:
        email = f's12-{role.value.lower()}@example.com'
        user = session.scalar(select(User).where(User.email == email))
        if user is None:
            user = User(email=email, password_hash=hash_password('S12-demo-password-2026'), role=role)
            session.add(user)
            session.flush()
        users[role.value.lower()] = user.id
    session.commit()
    print(json.dumps(users))
