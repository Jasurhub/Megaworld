from enum import StrEnum


class UserRole(StrEnum):
    admin = "admin"
    teacher = "teacher"
    student = "student"


class PermissionType(StrEnum):
    created_by_self = "created_by_self"
    assigned_by_admin = "assigned_by_admin"
