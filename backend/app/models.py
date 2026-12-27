from datetime import datetime, timezone

from sqlalchemy import ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Review(Base):
    __tablename__ = "reviews"

    id: Mapped[int] = mapped_column(primary_key=True)
    repository_owner: Mapped[str]
    repository_name: Mapped[str]
    pr_number: Mapped[int]
    pr_url: Mapped[str]
    pr_title: Mapped[str]
    pr_description: Mapped[str] = mapped_column(Text)
    author: Mapped[str]
    base_branch: Mapped[str]
    head_branch: Mapped[str]
    head_sha: Mapped[str]
    status: Mapped[str]
    created_at: Mapped[datetime] = mapped_column(
        default=lambda: datetime.now(timezone.utc))
    files: Mapped[list["ChangedFile"]] = relationship(
        cascade="all, delete-orphan")


class ChangedFile(Base):
    __tablename__ = "changed_files"

    id: Mapped[int] = mapped_column(primary_key=True)
    review_id: Mapped[int] = mapped_column(
        ForeignKey("reviews.id", ondelete="CASCADE"))
    file_path: Mapped[str]
    status: Mapped[str]
    additions: Mapped[int]
    deletions: Mapped[int]
    patch: Mapped[str | None] = mapped_column(Text)
    source_code: Mapped[str | None] = mapped_column(Text)
    note: Mapped[str | None]


class ReviewReport(Base):
    __tablename__ = "review_reports"

    review_id: Mapped[int] = mapped_column(
        ForeignKey("reviews.id", ondelete="CASCADE"), primary_key=True)
    data: Mapped[str] = mapped_column(Text)


class PublishedReview(Base):
    __tablename__ = "published_reviews"

    review_id: Mapped[int] = mapped_column(
        ForeignKey("reviews.id", ondelete="CASCADE"), primary_key=True)
    github_review_id: Mapped[str]
    published_at: Mapped[datetime] = mapped_column(
        default=lambda: datetime.now(timezone.utc))


class PublishedIssue(Base):
    __tablename__ = "published_issues"

    review_id: Mapped[int] = mapped_column(
        ForeignKey("reviews.id", ondelete="CASCADE"), primary_key=True)
    issue_index: Mapped[int] = mapped_column(primary_key=True)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(unique=True)
    password_hash: Mapped[str]


class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id: Mapped[int] = mapped_column(primary_key=True)
    review_id: Mapped[int] = mapped_column(
        ForeignKey("reviews.id", ondelete="CASCADE"))
    role: Mapped[str]
    content: Mapped[str] = mapped_column(Text)
