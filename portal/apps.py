"""AppConfig do Admin do portal.

Substitui o site padrão do ``django.contrib.admin`` pelo
:class:`portal.admin.AccountantAdminSite` via ``default_site``. Com isso, o
``django.contrib.admin.site`` global passa a ser o nosso site restrito, e todos
os ``@admin.register`` existentes continuam funcionando sem alteração.
"""
from django.contrib.admin.apps import AdminConfig


class PortalAdminConfig(AdminConfig):
    default_site = "portal.admin.AccountantAdminSite"
