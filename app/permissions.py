from app.models import Role

# Lowest to highest. Each role can see its own documents and those of the roles before it.
ROLE_ORDER = [Role.employee, Role.manager, Role.admin]


def visible_levels(role: Role) -> list[Role]:
    return ROLE_ORDER[: ROLE_ORDER.index(role) + 1]