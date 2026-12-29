from sqlalchemy.orm import Mapped, mapped_column,relationship
from base import Base
from sqlalchemy import ForeignKey, DateTime, func, CheckConstraint
from sqlalchemy.dialects.postgresql import UUID
import uuid
from files.settings import f_settings
from datetime import datetime

class User(Base):
    __tablename__="users"
    user_id : Mapped[uuid.UUID]=mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_name : Mapped[str] = mapped_column(unique=True)
    user_password : Mapped[str]
    requests_count : Mapped[int] = mapped_column(default=0,nullable=False)
    chats : Mapped[list["Chat"]] = relationship(back_populates="sender")
    memory : Mapped[str | None] = mapped_column(default=None)

class Message(Base):
    __tablename__="messages"
    message_id : Mapped[int] = mapped_column(primary_key=True)
    role : Mapped[str] = mapped_column(CheckConstraint("role IN ('model' , 'user')", name="role_valid"))
    chat_id : Mapped[int] = mapped_column(ForeignKey("chats.chat_id",ondelete="CASCADE"),index=True)
    created_at : Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    text : Mapped[str | None]
    chat : Mapped["Chat"] = relationship(back_populates="messages")

class Chat(Base):
    __tablename__="chats"
    chat_id : Mapped[int] = mapped_column(primary_key=True,index=True)
    sender_id : Mapped[uuid.UUID] = mapped_column(ForeignKey("users.user_id",ondelete="CASCADE"),index=True)
    sender : Mapped["User"] = relationship(back_populates="chats")
    title : Mapped[str | None] = mapped_column(default="новый чат")
    created_at : Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    messages : Mapped[list["Message"]] = relationship(back_populates="chat")

class Files(Base):
    __tablename__="files"
    file_id : Mapped[int] = mapped_column(primary_key=True)
    message_id : Mapped[int] = mapped_column(ForeignKey("messages.message_id", ondelete="CASCADE"))
    storage_path : Mapped[str]
    original_name : Mapped[str | None] = mapped_column(default=lambda: str(uuid.uuid4()))
    mime_type : Mapped[str]
    byte_size : Mapped[int] = mapped_column(CheckConstraint(f"byte_size <= {f_settings.ALLOWED_SIZE}", name="file_size_valid"))
