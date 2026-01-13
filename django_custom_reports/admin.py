# admin.py
from django.contrib import admin
from django.db.models import Count
from django.template.loader import render_to_string
from django.utils.html import format_html
from django.utils.safestring import mark_safe

from .models import ReportPageFormat, ReportTheme, Report


@admin.register(ReportPageFormat)
class ReportPageFormatAdmin(admin.ModelAdmin):
    """Admin for managing page formats (A4, Letter, etc.)."""

    list_display = (
        'name',
        'slug',
        'display_dimensions',
        'display_margins',
        'orientation',
        'is_default',
        'report_count',
    )
    list_filter = ('orientation', 'unit', 'is_default')
    search_fields = ('name', 'slug')
    ordering = ('name',)
    prepopulated_fields = {'slug': ('name',)}

    fieldsets = (
        (None, {
            'fields': ('name', 'slug', 'is_default'),
        }),
        ('Page Dimensions', {
            'fields': (
                ('width', 'height', 'unit'),
                'orientation',
            ),
            'description': 'Set the page size and orientation.',
        }),
        ('Margins', {
            'fields': (
                ('margin_top', 'margin_bottom'),
                ('margin_left', 'margin_right'),
            ),
            'description': 'Margins use the same unit as page dimensions.',
        }),
    )

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(
            _report_count=Count('report')
        )

    @admin.display(description='Dimensions')
    def display_dimensions(self, obj: ReportPageFormat) -> str:
        return f"{obj.width} × {obj.height} {obj.unit}"

    @admin.display(description='Margins (T/R/B/L)')
    def display_margins(self, obj: ReportPageFormat) -> str:
        return (
            f"{obj.margin_top}/{obj.margin_right}/"
            f"{obj.margin_bottom}/{obj.margin_left} {obj.unit}"
        )

    @admin.display(description='Reports', ordering='_report_count')
    def report_count(self, obj: ReportPageFormat) -> int:
        return obj._report_count

    actions = ['set_as_default']

    @admin.action(description='Set selected format as default')
    def set_as_default(self, request, queryset):
        if queryset.count() != 1:
            self.message_user(
                request,
                'Please select exactly one page format to set as default.',
                level='error'
            )
            return

        # Clear existing default
        ReportPageFormat.objects.filter(is_default=True).update(is_default=False)

        # Set new default
        queryset.update(is_default=True)

        self.message_user(
            request,
            f'"{queryset.first().name}" is now the default page format.'
        )


@admin.register(ReportTheme)
class ReportThemeAdmin(admin.ModelAdmin):
    """Admin for managing report themes."""

    list_display = (
        'name',
        'slug',
        'display_color_palette',
        'display_typography',
        'is_default',
        'report_count',
    )
    list_filter = ('is_default',)
    search_fields = ('name', 'slug')
    ordering = ('name',)
    prepopulated_fields = {'slug': ('name',)}

    fieldsets = (
        (None, {
            'fields': ('name', 'slug', 'is_default'),
        }),
        ('Colors', {
            'fields': (
                ('primary_color', 'secondary_color'),
                ('text_color', 'background_color'),
                'border_color',
            ),
            'description': 'Define the color palette for this theme.',
        }),
        ('Typography', {
            'fields': (
                'font_family',
                'heading_font_family',
                ('font_size_base', 'line_height'),
            ),
            'description': 'Define font settings for this theme.',
        }),
        ('Custom CSS', {
            'fields': ('custom_css',),
            'classes': ('collapse',),
            'description': (
                'Additional CSS for fine-tuning.  Supports template variables.  '
                'Will be sanitized before rendering.'
            ),
        }),
    )

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(
            _report_count=Count('report')
        )

    @admin.display(description='Colors')
    def display_color_palette(self, obj: ReportTheme) -> str:
        colors = [
            ('P', obj.primary_color, 'Primary'),
            ('S', obj.secondary_color, 'Secondary'),
            ('T', obj.text_color, 'Text'),
            ('Bg', obj.background_color, 'Background'),
            ('Bd', obj.border_color, 'Border'),
        ]

        swatches = []
        for label, color, title in colors:
            swatches.append(
                f'<span title="{title}:  {color}" style="'
                f'display: inline-block; '
                f'width: 24px; '
                f'height: 24px; '
                f'background-color: {color}; '
                f'border:  1px solid #ccc; '
                f'border-radius: 3px; '
                f'margin-right: 2px; '
                f'vertical-align: middle;'
                f'"></span>'
            )

        return mark_safe(''.join(swatches))

    @admin.display(description='Typography')
    def display_typography(self, obj: ReportTheme) -> str:
        # Extract first font from font-family stack
        primary_font = obj.font_family.split(',')[0].strip().strip('"\'')
        return f"{primary_font}, {obj.font_size_base}"

    @admin.display(description='Reports', ordering='_report_count')
    def report_count(self, obj: ReportTheme) -> int:
        return obj._report_count

    actions = ['set_as_default', 'duplicate_theme']

    @admin.action(description='Set selected theme as default')
    def set_as_default(self, request, queryset):
        if queryset.count() != 1:
            self.message_user(
                request,
                'Please select exactly one theme to set as default.',
                level='error'
            )
            return

        ReportTheme.objects.filter(is_default=True).update(is_default=False)
        queryset.update(is_default=True)

        self.message_user(
            request,
            f'"{queryset.first().name}" is now the default theme.'
        )

    @admin.action(description='Duplicate selected themes')
    def duplicate_theme(self, request, queryset):
        for theme in queryset:
            theme.pk = None
            theme.slug = f"{theme.slug}-copy"
            theme.name = f"{theme.name} (Copy)"
            theme.is_default = False
            theme.save()

        self.message_user(
            request,
            f'Successfully duplicated {queryset.count()} theme(s).'
        )

    class Media:
        css = {
            'all': ('django_custom_reports/admin/css/theme_admin.css',)
        }


# admin.py

@admin.register(Report)
class ReportAdmin(admin.ModelAdmin):
    """Admin for managing registered reports and their overrides."""

    change_list_template = 'django_custom_reports/admin/report_changelist.html'

    list_display = (
        'display_name',
        'name',
        'registration_status',
        'theme_display',
        'page_format_display',
        'is_active',
        'updated_at',
    )
    list_filter = ('is_active', 'theme', 'page_format')
    search_fields = ('name', 'verbose_name', 'description')
    ordering = ('name',)
    readonly_fields = ('name', 'registration_status', 'created_at', 'updated_at')
    autocomplete_fields = ('theme', 'page_format')
    date_hierarchy = 'created_at'

    fieldsets = (
        (None, {
            'fields': ('name', 'registration_status', 'verbose_name', 'description', 'is_active'),
        }),
        ('Styling Overrides', {
            'fields': ('theme', 'page_format'),
            'description': (
                'Override the default theme and page format for this report.  '
                'Leave empty to use the report\'s class defaults.'
            ),
        }),
        ('Custom CSS', {
            'fields': ('custom_css',),
            'classes': ('collapse',),
            'description': (
                'Additional CSS specific to this report. '
                'Applied after theme CSS.  Will be sanitized.'
            ),
        }),
        ('Metadata', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',),
        }),
    )

    def get_urls(self):
        from django.urls import path

        urls = super().get_urls()
        custom_urls = [
            path(
                'sync/',
                self.admin_site.admin_view(self.sync_view),
                name='django_custom_reports_report_sync',  # This becomes:  admin:django_custom_reports_report_sync
            ),
        ]
        # Custom URLs must come BEFORE the default URLs
        return custom_urls + urls

    def sync_view(self, request):
        """Handle sync button click from admin."""
        from django.http import HttpResponseRedirect
        from django.contrib import messages
        from django.urls import reverse

        from .registry import report_registry

        if request.method == 'POST':
            results = report_registry.sync_to_database()

            created = sum(1 for s in results.values() if s == 'created')
            updated = sum(1 for s in results.values() if s == 'updated')
            existing = sum(1 for s in results.values() if s == 'exists')
            errors = sum(1 for s in results.values() if s.startswith('error'))

            if errors:
                messages.warning(
                    request,
                    f'Sync completed with errors: {created} created, {existing} unchanged, {errors} errors.'
                )
            else:
                messages.success(
                    request,
                    f'Sync complete: {created} created, {existing} unchanged.'
                )

        # Redirect back to changelist
        return HttpResponseRedirect(
            reverse('admin:django_custom_reports_report_changelist')
        )

    @admin.display(description='Status')
    def registration_status(self, obj: Report) -> str:
        """Show if report class is currently registered."""
        from .registry import report_registry

        if report_registry.is_registered(obj.name):
            return format_html(
                '<span style="color: #28a745;">● Registered</span>'
            )
        return format_html(
            '<span style="color: #dc3545;">● Not registered</span>'
        )

    @admin.display(description='Report', ordering='verbose_name')
    def display_name(self, obj: Report) -> str:
        if obj.verbose_name:
            return obj.verbose_name
        return obj.name.split('.')[-1]

    @admin.display(description='Theme')
    def theme_display(self, obj: Report) -> str:
        if obj.theme:
            return format_html(
                '<span style="color: {};">●</span> {}',
                obj.theme.primary_color,
                obj.theme.name
            )
        return format_html(
            '<span style="color: #999;">—</span> '
            '<em style="color: #999;">Class default</em>'
        )

    @admin.display(description='Page Format')
    def page_format_display(self, obj: Report) -> str:
        if obj.page_format:
            return obj.page_format.name
        return format_html('<em style="color: #999;">Class default</em>')

    actions = ['activate_reports', 'deactivate_reports', 'reset_overrides', 'sync_from_registry']

    @admin.action(description='Activate selected reports')
    def activate_reports(self, request, queryset):
        updated = queryset.update(is_active=True)
        self.message_user(request, f'Activated {updated} report(s).')

    @admin.action(description='Deactivate selected reports')
    def deactivate_reports(self, request, queryset):
        updated = queryset.update(is_active=False)
        self.message_user(request, f'Deactivated {updated} report(s).')

    @admin.action(description='Reset styling overrides to defaults')
    def reset_overrides(self, request, queryset):
        updated = queryset.update(
            theme=None,
            page_format=None,
            custom_css=''
        )
        self.message_user(
            request,
            f'Reset styling overrides for {updated} report(s).'
        )

    @admin.action(description='Sync metadata from registered classes')
    def sync_from_registry(self, request, queryset):
        """Update selected reports with current class metadata."""
        from .registry import report_registry

        updated = 0
        for report in queryset:
            if report_registry.is_registered(report.name):
                report_class = report_registry.get(report.name)
                report.verbose_name = report_class._meta.verbose_name
                if not report.description:
                    report.description = getattr(report_class, '__doc__', '') or ''
                report.save()
                updated += 1

        self.message_user(request, f'Updated {updated} report(s) from registry.')

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        if obj is not None:
            from .registry import report_registry
            return not report_registry.is_registered(obj.name)
        return False


# Optional: Create an admin site grouping for reports
class ReportsAdminSite(admin.AdminSite):
    """Custom admin site for report management."""

    site_header = 'Django Reports Administration'
    site_title = 'Django Reports'
    index_title = 'Report Management'

# Uncomment to use a separate admin site for reports:
# reports_admin_site = ReportsAdminSite(name='reports_admin')
# reports_admin_site.register(ReportPageFormat, ReportPageFormatAdmin)
# reports_admin_site.register(ReportTheme, ReportThemeAdmin)
# reports_admin_site.register(Report, ReportAdmin)