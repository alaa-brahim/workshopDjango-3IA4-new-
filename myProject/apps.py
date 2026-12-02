from django.contrib.admin.apps import AdminConfig


class TransConnectAdminConfig(AdminConfig):
    # Remplace admin.site par notre site (qui ajoute /admin/health-check/)
    default_site = 'myProject.admin_site.TransConnectAdminSite'
