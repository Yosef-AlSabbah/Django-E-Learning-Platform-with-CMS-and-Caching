from django.contrib import admin

from .models import Certificate


@admin.register(Certificate)
class CertificateAdmin(admin.ModelAdmin):
    list_display = ['course_title', 'student_name', 'issued_on', 'code']
    search_fields = ['course_title', 'student_name', 'code']
    raw_id_fields = ['user', 'course']
    readonly_fields = ['code', 'issued_on']
