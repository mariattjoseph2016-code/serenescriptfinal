from django.contrib import admin
from django.contrib.admin import AdminSite
from django.contrib.auth.models import User
from django.shortcuts import render
from django.urls import path
from django.db.models import Count, Q
from django.utils import timezone
from .models import DiaryEntry, AccessRequest, SharedEntry, Template, Font, UserProfile

class MemoirNestAdminSite(AdminSite):
    site_header = 'Serene Script Administration'
    site_title = 'Serene Script Admin Portal'
    index_title = 'Welcome to Serene Script Admin Portal'
    
    def get_app_list(self, request):
        app_list = super().get_app_list(request)
        
        # Add custom admin pages to the sidebar
        custom_app = {
            'name': 'Custom Reports',
            'app_label': 'custom_reports',
            'app_url': '/admin/custom-reports/',
            'has_module_perms': True,
            'models': [
                {
                    'name': 'Users Details',
                    'object_name': 'UsersDetails',
                    'admin_url': '/admin/users-details/',
                    'view_only': False,
                },
                {
                    'name': 'Entries Details',
                    'object_name': 'EntriesDetails',
                    'admin_url': '/admin/entries-details/',
                    'view_only': False,
                },
                {
                    'name': 'Templates Details',
                    'object_name': 'TemplatesDetails',
                    'admin_url': '/admin/templates-details/',
                    'view_only': False,
                },
                {
                    'name': 'Fonts Details',
                    'object_name': 'FontsDetails',
                    'admin_url': '/admin/fonts-details/',
                    'view_only': False,
                },
                {
                    'name': 'Premium Users Details',
                    'object_name': 'PremiumUsersDetails',
                    'admin_url': '/admin/premium-users-details/',
                    'view_only': False,
                },
                {
                    'name': 'Active Shares',
                    'object_name': 'ActiveShares',
                    'admin_url': '/admin/active-shares/',
                    'view_only': False,
                },
            ],
        }
        
        app_list.append(custom_app)
        return app_list
    
    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path('users-details/', self.admin_view(self.users_details_view), name='users-details'),
            path('entries-details/', self.admin_view(self.entries_details_view), name='entries-details'),
            path('templates-details/', self.admin_view(self.templates_details_view), name='templates-details'),
            path('fonts-details/', self.admin_view(self.fonts_details_view), name='fonts-details'),
            path('premium-users-details/', self.admin_view(self.premium_users_details_view), name='premium-users-details'),
            path('active-shares/', self.admin_view(self.active_shares_view), name='active-shares'),
        ]
        return custom_urls + urls
    
    def users_details_view(self, request):
        users = User.objects.all().annotate(
            entry_count=Count('diaryentry'),
            is_premium=Q(userprofile__is_premium=True)
        )
        context = {
            'title': 'Users Details',
            'users': users,
            'total_users': users.count(),
            'active_users': users.filter(is_active=True).count(),
            'inactive_users': users.filter(is_active=False).count(),
            'staff_users': users.filter(is_staff=True).count(),
            'superusers': users.filter(is_superuser=True).count(),
            'is_nav_sidebar_enabled': True,
            'has_permission': True,
        }
        return render(request, 'diary/admin_users.html', context)
    
    def entries_details_view(self, request):
        entries = DiaryEntry.objects.all()
        context = {
            'title': 'Entries Details',
            'entries': entries,
            'total_entries': entries.count(),
            'public_entries': entries.filter(is_public=True).count(),
            'private_entries': entries.filter(is_public=False).count(),
            'is_nav_sidebar_enabled': True,
            'has_permission': True,
        }
        return render(request, 'diary/admin_entries.html', context)
    
    def templates_details_view(self, request):
        templates = Template.objects.all()
        context = {
            'title': 'Templates Details',
            'templates': templates,
            'total_templates': templates.count(),
            'premium_templates': templates.filter(is_premium=True).count(),
            'free_templates': templates.filter(is_premium=False).count(),
            'is_nav_sidebar_enabled': True,
            'has_permission': True,
        }
        return render(request, 'diary/admin_templates.html', context)
    
    def fonts_details_view(self, request):
        fonts = Font.objects.all()
        context = {
            'title': 'Fonts Details',
            'fonts': fonts,
            'total_fonts': fonts.count(),
            'premium_fonts': fonts.filter(is_premium=True).count(),
            'free_fonts': fonts.filter(is_premium=False).count(),
            'is_nav_sidebar_enabled': True,
            'has_permission': True,
        }
        return render(request, 'diary/admin_fonts.html', context)
    
    def premium_users_details_view(self, request):
        premium_users = User.objects.filter(userprofile__is_premium=True)
        context = {
            'title': 'Premium Users Details',
            'premium_users': premium_users,
            'total_premium_users': premium_users.count(),
            'active_premium_users': premium_users.filter(is_active=True).count(),
            'expired_premium_users': premium_users.filter(userprofile__premium_expiry__lt=timezone.now()).count(),
            'now': timezone.now(),
            'is_nav_sidebar_enabled': True,
            'has_permission': True,
        }
        return render(request, 'diary/admin_premium_users.html', context)
    
    def active_shares_view(self, request):
        active_shares = SharedEntry.objects.all()
        context = {
            'title': 'Active Shares',
            'active_shares': active_shares,
            'total_shares': active_shares.count(),
            'expired_shares': active_shares.filter(expires_at__lt=timezone.now()).count(),
            'active_shares_count': active_shares.filter(Q(expires_at__gt=timezone.now()) | Q(expires_at__isnull=True)).count(),
            'now': timezone.now(),
            'is_nav_sidebar_enabled': True,
            'has_permission': True,
        }
        return render(request, 'diary/admin_active_shares.html', context)

admin_site = MemoirNestAdminSite(name='admin')

# Register your models here
admin_site.register(User)
admin_site.register(DiaryEntry)
admin_site.register(AccessRequest)
admin_site.register(SharedEntry)
admin_site.register(Template)
admin_site.register(Font)
admin_site.register(UserProfile)
