from rest_framework.permissions import BasePermission


class IsAdminRole(BasePermission):
    message = 'Permission refusee. Role admin requis.'

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.is_active
            and request.user.role == request.user.Role.ADMIN
        )


class IsScannerRole(BasePermission):
    message = 'Permission refusee. Role scanner requis.'

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.is_active
            and request.user.role == request.user.Role.SCANNER
        )


class IsActiveAuthenticated(BasePermission):
    message = 'Compte desactive.'

    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.is_active)
