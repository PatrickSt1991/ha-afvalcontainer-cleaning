import voluptuous as vol
import homeassistant.helpers.config_validation as cv
from homeassistant.components.sensor import PLATFORM_SCHEMA
from homeassistant.core import callback

from .const.const import (
    _LOGGER,
    CONF_COLLECTOR,
    CONF_EXCLUDE_LIST,
    CONF_EXCLUDE_PICKUP_TODAY,
    CONF_DATE_ISOFORMAT,
    CONF_ID,
    CONF_POSTAL_CODE,
    CONF_STREET_NUMBER,
    CONF_SUFFIX,
    DOMAIN,
)
from .sensor_custom import CustomSensor
from .sensor_diagnostic import LastServerUpdateSensor
from .sensor_provider import ProviderSensor


PLATFORM_SCHEMA = PLATFORM_SCHEMA.extend(
    {
        vol.Optional(CONF_COLLECTOR, default="cleanprofs"): cv.string,
        vol.Required(CONF_POSTAL_CODE): cv.string,
        vol.Required(CONF_STREET_NUMBER): cv.string,
        vol.Optional(CONF_SUFFIX, default=""): cv.string,
        vol.Optional(CONF_EXCLUDE_PICKUP_TODAY, default=True): cv.boolean,
        vol.Optional(CONF_DATE_ISOFORMAT, default=False): cv.boolean,
        vol.Optional(CONF_EXCLUDE_LIST, default=""): cv.string,
        vol.Optional(CONF_ID, default=""): cv.string,
    }
)


async def async_setup_entry(hass, entry, async_add_entities):
    """Set up sensors from a config entry using the shared coordinator."""
    coordinator = hass.data[DOMAIN][entry.entry_id]

    if coordinator.data is None:
        _LOGGER.warning("No data available from coordinator; sensors cannot be created.")
        return

    known_provider_types = set(coordinator.data["waste_data_with_today"].keys())
    waste_types_custom = set(coordinator.data["waste_data_custom"].keys())

    if not known_provider_types:
        _LOGGER.info(
            "No cleaning schedule available yet; container sensors will be added once the provider publishes dates"
        )

    entities = [
        ProviderSensor(coordinator, waste_type, entry.data)
        for waste_type in known_provider_types
    ] + [
        CustomSensor(coordinator, waste_type, entry.data)
        for waste_type in waste_types_custom
    ] + [
        LastServerUpdateSensor(coordinator, entry.data)
    ]

    _LOGGER.debug("Adding %d sensors for Container Cleaning", len(entities))
    async_add_entities(entities)

    @callback
    def _async_add_new_provider_sensors() -> None:
        """Add sensors for waste types that appear after setup (e.g. a newly published schedule)."""
        if coordinator.data is None:
            return
        new_types = set(coordinator.data["waste_data_with_today"].keys()) - known_provider_types
        if not new_types:
            return
        known_provider_types.update(new_types)
        _LOGGER.debug("Adding sensors for new waste types: %s", ", ".join(sorted(new_types)))
        async_add_entities(
            ProviderSensor(coordinator, waste_type, entry.data) for waste_type in new_types
        )

    entry.async_on_unload(coordinator.async_add_listener(_async_add_new_provider_sensors))

