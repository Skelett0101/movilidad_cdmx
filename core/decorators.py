from functools import wraps

from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied


def rol_requerido(rol):
    """Uso: @rol_requerido('trafico') encima de cada vista del departamento."""
    def decorador(vista):
        @wraps(vista)
        @login_required
        def interna(request, *args, **kwargs):
            if request.user.is_superuser or request.user.rol == rol:
                return vista(request, *args, **kwargs)
            raise PermissionDenied
        return interna
    return decorador
