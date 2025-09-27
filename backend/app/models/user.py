"""
User model definition.

Each user represents an individual lifter.  At minimum, an email or
display name can be stored.  Additional authentication attributes may be
added later (e.g. hashed passwords).
"""

from sqlalchemy import Column, Integer, String

from .base import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, nullable=True)
    display_name = Column(String, nullable=True)

    def __repr__(self) -> str:
        return f"<User id={self.id} email={self.email!r}>"