from django import template
from core.models import Project, Skill, Service, Testimonial, ContactMessage

register = template.Library()


@register.simple_tag
def steep_dashboard_stats():
    """Read-only counts for the admin dashboard stat tiles."""
    return {
        "projects": Project.objects.count(),
        "skills": Skill.objects.count(),
        "services": Service.objects.count(),
        "testimonials": Testimonial.objects.count(),
        "unread_messages": ContactMessage.objects.filter(lu=False).count(),
    }
