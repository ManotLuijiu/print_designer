from typing import Any, Dict, cast

import frappe
from frappe import _

from print_designer.utils.errors import throw_always


@frappe.whitelist()
def validate_watermark_settings(doc, method=None):
    """
    Validation hook for Watermark Settings DocType
    Called automatically when Watermark Settings is saved
    """
    try:
        # Validate font size range
        if doc.default_font_size and (doc.default_font_size < 8 or doc.default_font_size > 72):
            frappe.throw(_("Default font size must be between 8 and 72 pixels"))

        # Validate opacity range
        if doc.default_opacity and (doc.default_opacity < 0 or doc.default_opacity > 1):
            frappe.throw(_("Default opacity must be between 0 and 1"))

        # Validate template names are unique
        template_names = []
        for template in doc.watermark_templates:
            if template.template_name in template_names:
                frappe.throw(_("Template name '{0}' is duplicated").format(template.template_name))
            template_names.append(template.template_name)

            # Validate template settings
            if template.font_size and (template.font_size < 8 or template.font_size > 72):
                frappe.throw(
                    _("Font size in template '{0}' must be between 8 and 72 pixels").format(
                        template.template_name
                    )
                )

            if template.opacity and (template.opacity < 0 or template.opacity > 1):
                frappe.throw(
                    _("Opacity in template '{0}' must be between 0 and 1").format(
                        template.template_name
                    )
                )

        # Validate print format configs
        format_names = []
        for config in doc.print_format_configs:
            if config.print_format in format_names:
                frappe.throw(
                    _("Print Format '{0}' is configured multiple times").format(config.print_format)
                )
            format_names.append(config.print_format)

            # Validate override settings
            if config.override_settings:
                if config.font_size and (config.font_size < 8 or config.font_size > 72):
                    frappe.throw(
                        _("Override font size for '{0}' must be between 8 and 72 pixels").format(
                            config.print_format
                        )
                    )

                if config.opacity and (config.opacity < 0 or config.opacity > 1):
                    frappe.throw(
                        _("Override opacity for '{0}' must be between 0 and 1").format(
                            config.print_format
                        )
                    )

    except Exception as e:
        frappe.log_error(f"Watermark validation error: {str(e)}")
        frappe.throw(_("Validation error: {0}").format(str(e)))


def get_watermark_settings() -> Any:
    """
    Return the Watermark Settings document (or None when it does not exist).

    The DocType is not a Single DocType, so neither `frappe.get_single` nor
    `frappe.db.exists(dt, dt)` resolves the record: `get_single` looks for a
    row named after the DocType and `exists(dt, dt)` always returns a value
    ("single always exists"). The record is looked up by its actual name.
    """
    name = cast("Any", frappe.db.get_value("Watermark Settings", {}, "name"))
    if not name:
        return None

    return frappe.get_doc("Watermark Settings", name)


def clear_watermark_cache(doc=None, method=None):
    """
    Clear watermark cache when settings are updated
    Called automatically when Watermark Settings is saved
    """
    try:
        # Clear general watermark cache
        cache = cast("Any", frappe.cache)
        cache.delete_key("watermark_settings")
        cache.delete_key("watermark_templates")

        # Clear print format specific caches
        if doc and doc.print_format_configs:
            for config in doc.print_format_configs:
                cache_key = f"watermark_config_{config.print_format}"
                cache.delete_key(cache_key)

        frappe.publish_realtime(
            "watermark_settings_updated",
            {"message": "Watermark settings have been updated"},
        )

    except Exception as e:
        frappe.log_error(f"Error clearing watermark cache: {str(e)}")


def clear_format_watermark_cache(doc, method=None):
    """
    Clear cache for specific print format when it's updated
    Optional hook for Print Format updates
    """
    try:
        if doc.name:
            cache_key = f"watermark_config_{doc.name}"
            cache = cast("Any", frappe.cache)
            cache.delete_key(cache_key)
    except Exception as e:
        frappe.log_error(f"Error clearing format cache: {str(e)}")


# Optional: Add caching to improve performance
def get_cached_watermark_config(print_format):
    """
    Get watermark config with caching for better performance
    """
    cache_key = f"watermark_config_{print_format}"
    cache = cast("Any", frappe.cache)
    config = cache.get_value(cache_key)

    if config is None:
        config = get_watermark_config_for_print_format(print_format)
        # Cache for 1 hour
        cache.set_value(cache_key, config, expires_in_sec=3600)

    return config


@frappe.whitelist()
def get_watermark_config_for_print_format(print_format: str) -> Dict:
    """
    Get watermark configuration for specific print format

    Args:
        print_format: Name of the print format

    Returns:
        Dict containing watermark configuration
    """
    try:
        # Get global watermark settings - check if doctype exists first
        if not frappe.db.exists("DocType", "Watermark Settings"):
            return {"enabled": False, "error": "Watermark Settings DocType not installed"}

        settings = get_watermark_settings()
        if not settings:
            return {"enabled": False, "error": "Watermark Settings record not configured"}

        if not settings.enabled:
            return {"enabled": False}

        # Check for print format specific configuration
        format_config = None
        for config in settings.print_format_configs:
            if config.print_format == print_format:
                format_config = config
                break

        if format_config:
            # Use template configuration or overrides
            if format_config.watermark_template and not format_config.override_settings:
                template_config = get_watermark_template_config(format_config.watermark_template)
                return {
                    "enabled": True,
                    "source": "template",
                    "template_name": format_config.watermark_template,
                    **template_config,
                }
            elif format_config.override_settings:
                # Use override settings
                return {
                    "enabled": True,
                    "source": "override",
                    "watermark_mode": format_config.watermark_mode or settings.default_mode,
                    "font_size": format_config.font_size or settings.default_font_size,
                    "position": format_config.position or settings.default_position,
                    "position_custom": format_config.position_custom,
                    "position_top": format_config.position_top,
                    "position_right": format_config.position_right,
                    "position_bottom": format_config.position_bottom,
                    "position_left": format_config.position_left,
                    "font_family": format_config.font_family or settings.default_font_family,
                    "color": format_config.color or settings.default_color,
                    "opacity": format_config.opacity or settings.default_opacity,
                    "custom_text": format_config.custom_text,
                }

        # Return default settings
        # IMPORTANT: Fall back to Print Settings values if Watermark Settings defaults are not set
        ps = frappe.get_single("Print Settings")
        return {
            "enabled": True,
            "source": "default",
            "watermark_mode": settings.default_mode,
            "font_size": settings.default_font_size or ps.get("watermark_font_size") or 24,
            "position": settings.default_position,
            "position_custom": settings.default_position_custom,
            "position_top": settings.default_position_top,
            "position_right": settings.default_position_right,
            "position_bottom": settings.default_position_bottom,
            "position_left": settings.default_position_left,
            "font_family": settings.default_font_family
            or ps.get("watermark_font_family")
            or "Sarabun",
            "color": settings.default_color,
            "opacity": settings.default_opacity,
            "custom_text": None,
        }

    except Exception as e:
        frappe.log_error(f"Error getting watermark config: {str(e)}")
        return {"enabled": False, "error": str(e)}


@frappe.whitelist()
def get_watermark_template_config(template_name: str) -> Dict:
    """
    Get configuration for a specific watermark template

    Args:
        template_name: Name of the watermark template

    Returns:
        Dict containing template configuration
    """
    try:
        # The watermark templates are child rows of the Watermark Settings, they
        # are stored with the template name and not with a document name.
        settings = get_watermark_settings()
        template: Any = None
        if settings:
            for row in settings.watermark_templates:
                if row.template_name == template_name:
                    template = row
                    break

        if template is None:
            throw_always(_("Watermark Template '{0}' not found").format(template_name))

        # Get Print Settings fallback values
        ps = frappe.get_single("Print Settings")

        return {
            "watermark_mode": template.watermark_mode,
            "font_size": template.font_size or ps.get("watermark_font_size") or 24,
            "position": template.position,
            "position_custom": template.position_custom,
            "position_top": template.position_top,
            "position_right": template.position_right,
            "position_bottom": template.position_bottom,
            "position_left": template.position_left,
            "font_family": template.font_family or ps.get("watermark_font_family") or "Sarabun",
            "color": template.color,
            "opacity": template.opacity,
            "custom_text": template.custom_text,
            "description": template.description,
        }

    except frappe.ValidationError:
        raise
    except Exception as e:
        frappe.log_error(f"Error getting template config: {str(e)}")
        throw_always(_("Error retrieving template configuration"))


@frappe.whitelist()
def get_available_watermark_templates() -> list:
    """
    Get list of available watermark templates

    Returns:
        List of template dictionaries with name and description
    """
    try:
        # Check if Watermark Settings doctype exists
        if not frappe.db.exists("DocType", "Watermark Settings"):
            return []
        settings = get_watermark_settings()
        if not settings:
            return []
        templates = []

        for template in settings.watermark_templates:
            templates.append(
                {
                    "name": template.template_name,
                    "watermark_mode": template.watermark_mode,
                    "description": template.description or f"Template: {template.template_name}",
                }
            )

        return templates

    except Exception as e:
        frappe.log_error(f"Error getting templates: {str(e)}")
        return []


@frappe.whitelist()
def save_print_format_watermark_config(print_format: str, config: Dict) -> Dict:
    """
    Save watermark configuration for a print format

    Args:
        print_format: Name of the print format
        config: Configuration dictionary

    Returns:
        Success/failure response
    """
    try:
        # Check if Watermark Settings doctype exists
        if not frappe.db.exists("DocType", "Watermark Settings"):
            return {"success": False, "error": "Watermark Settings DocType not installed"}
        settings = get_watermark_settings()
        if not settings:
            try:
                ws = frappe.get_doc({"doctype": "Watermark Settings", "enabled": 0})
                ws.insert(ignore_permissions=True)
                settings = get_watermark_settings()
            except Exception:
                pass

        if not settings:
            return {"success": False, "error": "Watermark Settings record not configured"}

        # Find existing configuration
        existing_config = None
        for i, pf_config in enumerate(settings.print_format_configs):
            if pf_config.print_format == print_format:
                existing_config = i
                break

        # Prepare config data
        config_data = {
            "print_format": print_format,
            "watermark_template": config.get("watermark_template"),
            "override_settings": config.get("override_settings", 0),
        }

        if config.get("override_settings"):
            config_data.update(
                {
                    "watermark_mode": config.get("watermark_mode"),
                    "font_size": config.get("font_size"),
                    "position": config.get("position"),
                    "position_custom": config.get("position_custom"),
                    "position_top": config.get("position_top"),
                    "position_right": config.get("position_right"),
                    "position_bottom": config.get("position_bottom"),
                    "position_left": config.get("position_left"),
                    "font_family": config.get("font_family"),
                    "color": config.get("color"),
                    "opacity": config.get("opacity"),
                    "custom_text": config.get("custom_text"),
                }
            )

        if existing_config is not None:
            # Update existing configuration
            settings.print_format_configs[existing_config].update(config_data)
        else:
            # Add new configuration
            settings.append("print_format_configs", config_data)

        # The "watermark_template" field stores the name of a watermark
        # template. It used to be a Link to the child table "Watermark
        # Template", a Link to a child table can never be validated because the
        # child rows are stored with a hash as name. The link validation is
        # skipped so the configuration also works on sites where the field is
        # not migrated to a Data field yet.
        settings.flags.ignore_links = True
        settings.save()

        return {
            "success": True,
            "message": _("Watermark configuration saved successfully"),
        }

    except Exception as e:
        frappe.log_error(f"Error saving watermark config: {str(e)}")
        return {"success": False, "error": str(e)}


@frappe.whitelist()
def create_watermark_template(template_data: Dict) -> Dict:
    """
    Create a new watermark template

    Args:
        template_data: Template configuration dictionary

    Returns:
        Success/failure response with template name
    """
    try:
        # Check if Watermark Settings exists and has record
        if not frappe.db.exists("DocType", "Watermark Settings"):
            return {"success": False, "error": "Watermark Settings DocType not installed"}
        settings = get_watermark_settings()
        if not settings:
            # Create initial record
            try:
                ws = frappe.get_doc({"doctype": "Watermark Settings", "enabled": 0})
                ws.insert(ignore_permissions=True)
                settings = get_watermark_settings()
            except Exception:
                pass

        if not settings:
            return {"success": False, "error": "Watermark Settings record not configured"}

        # Validate template name uniqueness
        existing_names = [t.template_name for t in settings.watermark_templates]
        if template_data.get("template_name") in existing_names:
            return {"success": False, "error": _("Template name already exists")}

        # Add new template
        settings.append("watermark_templates", template_data)
        settings.save()

        return {
            "success": True,
            "message": _("Watermark template created successfully"),
            "template_name": template_data.get("template_name"),
        }

    except Exception as e:
        frappe.log_error(f"Error creating template: {str(e)}")
        return {"success": False, "error": str(e)}


@frappe.whitelist()
def migrate_legacy_watermark_settings():
    """
    Migrate legacy custom field watermark settings to new DocType structure

    Returns:
        Migration status and report
    """
    try:
        # Check if Print Settings has legacy custom fields
        print_settings = frappe.get_single("Print Settings")

        migration_report = {"migrated_settings": 0, "migrated_formats": 0, "errors": []}

        # Create or update Watermark Settings
        watermark_settings = get_watermark_settings()
        if not watermark_settings:
            watermark_settings = cast("Any", frappe.new_doc("Watermark Settings"))
            watermark_settings.insert(ignore_permissions=True)

        # Migrate global settings from custom fields if they exist
        legacy_fields = [
            "watermark_enabled",
            "watermark_default_mode",
            "watermark_font_size",
            "watermark_position",
            "watermark_font_family",
            "watermark_color",
            "watermark_opacity",
        ]

        migrated_any = False
        for field in legacy_fields:
            if hasattr(print_settings, field) and print_settings.get(field):
                migrated_any = True
                # Map legacy field to new field
                if field == "watermark_enabled":
                    watermark_settings.set("enabled", print_settings.get(field))
                elif field == "watermark_default_mode":
                    watermark_settings.set("default_mode", print_settings.get(field))
                elif field == "watermark_font_size":
                    watermark_settings.set("default_font_size", print_settings.get(field))
                elif field == "watermark_position":
                    watermark_settings.set("default_position", print_settings.get(field))
                elif field == "watermark_font_family":
                    watermark_settings.set("default_font_family", print_settings.get(field))
                elif field == "watermark_color":
                    watermark_settings.set("default_color", print_settings.get(field))
                elif field == "watermark_opacity":
                    watermark_settings.set("default_opacity", print_settings.get(field))

        if migrated_any:
            watermark_settings.save()
            migration_report["migrated_settings"] = 1

        return {
            "success": True,
            "message": _("Migration completed successfully"),
            "report": migration_report,
        }

    except Exception as e:
        frappe.log_error(f"Error during migration: {str(e)}")
        return {"success": False, "error": str(e)}


def cleanup_watermark_cache():
    """
    Daily cleanup task for watermark cache
    Called by scheduler to clean up old watermark cache entries
    """
    try:
        cache = cast("Any", frappe.cache)

        # List of cache keys to clean up
        cache_keys_to_clean = ["watermark_settings", "watermark_templates"]

        # Clean up main cache keys
        for key in cache_keys_to_clean:
            cache.delete_key(key)

        # Clean up format-specific cache keys
        # Get all print formats and clean their watermark cache
        print_formats = frappe.get_all("Print Format", pluck="name")

        cleaned_count = 0
        for print_format in print_formats:
            cache_key = f"watermark_config_{print_format}"
            if cache.get_value(cache_key):
                cache.delete_key(cache_key)
                cleaned_count += 1

        frappe.logger().info(
            f"Watermark cache cleanup completed. Cleaned {cleaned_count} format-specific cache entries."
        )

        return {
            "success": True,
            "cleaned_count": cleaned_count,
            "message": f"Cleaned up {cleaned_count} watermark cache entries",
        }

    except Exception as e:
        frappe.log_error(
            f"Error during watermark cache cleanup: {str(e)}", "Watermark Cache Cleanup"
        )
        frappe.logger().error(f"Watermark cache cleanup failed: {str(e)}")
        return {"success": False, "error": str(e)}


@frappe.whitelist()
def get_permission_query_conditions(user=None):
    """
    Permission query conditions for Watermark Template
    """
    if not user:
        user = frappe.session.user

    # Allow system managers and administrators full access
    if "System Manager" in frappe.get_roles(user) or user == "Administrator":
        return ""

    # For other users, they can only see templates they created or public ones
    return f"""(
        `tabWatermark Template`.owner = '{user}' 
        OR `tabWatermark Template`.is_public = 1
    )"""
