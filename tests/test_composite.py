"""Minimal composite checks: the package imports, the preset is coherent,
the Django app mounts.
"""
from stapel_booking import preset


def test_preset_is_coherent():
    # The composite's own app slot is present (glue must live in
    # INSTALLED_APPS — STAPEL_LIBS grabli 5.8) and prefixes are unique.
    assert "stapel_booking" in preset.INSTALLED_APPS
    prefixes = [p for p, _ in preset.URL_INCLUDES]
    assert len(prefixes) == len(set(prefixes))
    # The composite mounts no urls of its own (http=False — glue only).
    assert not any(m.startswith("stapel_booking") for _, m in preset.URL_INCLUDES)


def test_app_config_mounts():
    from django.apps import apps

    cfg = apps.get_app_config("booking")
    assert cfg.name == "stapel_booking"


def test_refusal_envelope_is_wired_in_this_harness():
    """The suite's own settings reach core's DRF exception handler.

    stapel-booking is a composite preset: it mounts no urls of its own, so
    there is no protected endpoint here to fire an unauthenticated request
    at. The seam is asserted directly instead — core's system check reads
    ``rest_framework.settings.api_settings``, i.e. what DRF will actually
    call, so an absent ``EXCEPTION_HANDLER`` key reads here as DRF's own
    handler — which is what core's stapel_core.error_envelope.W001 reports.
    Before this harness carried the key, this failed.
    """
    from rest_framework.settings import api_settings

    from stapel_core.django.api.errors import stapel_exception_handler

    # ``api_settings`` is the authority on purpose, and the same one core's
    # check reads: it layers this deployment's REST_FRAMEWORK over DRF's
    # defaults and performs the import, so an absent key reads here as
    # ``rest_framework.views.exception_handler`` — which is the degradation.
    # Asserted by identity rather than through
    # ``stapel_core.django.exception_handler_checks`` (core 0.61.1) so the
    # test runs on this package's declared stapel-core floor.
    assert api_settings.EXCEPTION_HANDLER is stapel_exception_handler


def test_listings_publish_has_a_category_provider():
    """BK-1: publish calls the ``categories.features`` comm Function, so the
    preset installs and mounts its provider; both mount at ``<mod>/api/``
    (BK-3), the prefix the canon and every generated client call."""
    assert "stapel_categories" in preset.INSTALLED_APPS
    assert preset.INSTALLED_APPS.index("stapel_categories") < preset.INSTALLED_APPS.index(
        "stapel_listings"
    )
    mounts = {module: prefix for prefix, module in preset.URL_INCLUDES}
    assert mounts["stapel_categories.urls"] == "categories/api/"
    assert mounts["stapel_listings.urls"] == "listings/api/"


def test_a_published_resource_is_not_left_pending():
    """BK-2: no stapel-moderation in this scenario, so nothing would ever
    approve a listing held at listings' default "pre" gate."""
    assert preset.SETTINGS_DEFAULTS["STAPEL_LISTINGS"]["AUTO_APPROVE_ON_PUBLISH"] is True
    assert "stapel_moderation" not in preset.INSTALLED_APPS


def test_reservations_companion_books_listings_through_listings_own_function():
    """The preset registers reservations' `listing` type against a Function
    listings really provides — a default naming a function nobody answers
    would turn every booking into a 503."""
    from stapel_core.comm.registry import function_registry

    entry = preset.SETTINGS_DEFAULTS["STAPEL_RESERVATIONS"]["BOOKABLE_TYPES"]["listing"]
    assert entry == {"resolve": "listings.bookables"}
    assert entry["resolve"] in function_registry.names()
    assert "stapel_reservations" not in preset.INSTALLED_APPS  # a companion, not a member
