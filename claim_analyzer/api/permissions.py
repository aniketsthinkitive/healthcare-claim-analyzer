from rest_framework.permissions import IsAuthenticated


class HasPHIAccess(IsAuthenticated):
    """
    Permission class for PHI-containing endpoints.
    Extends IsAuthenticated. In production, add group/role checks.
    """

    def has_permission(self, request, view):
        if not super().has_permission(request, view):
            return False
        # In production, check for specific group membership:
        # return request.user.groups.filter(name='claim_viewer').exists()
        return True
