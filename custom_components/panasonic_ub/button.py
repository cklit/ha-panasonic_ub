"""Button entities for Panasonic UB Blu-ray remote keys."""

from __future__ import annotations

from dataclasses import dataclass
import logging

from homeassistant.components.button import ButtonEntity, ButtonEntityDescription
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, device_info_for
from .coordinator import PanasonicUBCoordinator

_LOGGER = logging.getLogger(__name__)


@dataclass(frozen=True, kw_only=True)
class PanasonicButtonDescription(ButtonEntityDescription):
    """Describes a Panasonic remote key button."""

    command: str


def _btn(command: str, icon: str, enabled: bool = True) -> PanasonicButtonDescription:
    return PanasonicButtonDescription(
        key=command.lower(),
        translation_key=command.lower(),
        command=command,
        icon=icon,
        entity_registry_enabled_default=enabled,
    )


BUTTONS: tuple[PanasonicButtonDescription, ...] = (
    # Power
    _btn("POWER_ON", "mdi:power"),
    _btn("POWER_OFF", "mdi:power-off"),
    # Transport
    _btn("PLAY", "mdi:play"),
    _btn("PAUSE", "mdi:pause"),
    _btn("STOP", "mdi:stop"),
    _btn("SKIP_FWD", "mdi:skip-next"),
    _btn("SKIP_REV", "mdi:skip-previous"),
    _btn("SCAN_FWD", "mdi:fast-forward"),
    _btn("SCAN_REV", "mdi:rewind"),
    _btn("OPEN_CLOSE", "mdi:eject"),
    _btn("MANUAL_SKIP_MINUS_10", "mdi:rewind-10"),
    _btn("MANUAL_SKIP_PLUS_60", "mdi:fast-forward-60"),
    # Navigation
    _btn("UP", "mdi:chevron-up"),
    _btn("DOWN", "mdi:chevron-down"),
    _btn("LEFT", "mdi:chevron-left"),
    _btn("RIGHT", "mdi:chevron-right"),
    _btn("ENTER", "mdi:checkbox-blank-circle-outline"),
    _btn("RETURN", "mdi:keyboard-return"),
    _btn("INFO", "mdi:information-outline"),
    _btn("HOME", "mdi:home"),
    _btn("OPTION", "mdi:dots-horizontal"),
    _btn("TOP_MENU", "mdi:menu"),
    _btn("POPUP_MENU", "mdi:menu-open"),
    _btn("CLEAR", "mdi:backspace-outline"),
    _btn("SETUP", "mdi:cog"),
    # Colour keys
    _btn("RED", "mdi:alpha-r-circle"),
    _btn("GREEN", "mdi:alpha-g-circle"),
    _btn("YELLOW", "mdi:alpha-y-circle"),
    _btn("BLUE", "mdi:alpha-b-circle"),
    # Audio / video features
    _btn("AUDIO", "mdi:speaker"),
    _btn("SUBTITLE", "mdi:subtitles"),
    _btn("CLOSED_CAPTION", "mdi:closed-caption"),
    _btn("PLAYBACK_INFO", "mdi:information-variant"),
    _btn("HDR_SETTING", "mdi:hdr"),
    _btn("PICTURE_SETTING", "mdi:image-edit"),
    _btn("SOUND_EFFECT", "mdi:surround-sound"),
    _btn("HIGH_CLARITY", "mdi:music-clef-treble"),
    # Apps
    _btn("NETFLIX", "mdi:netflix"),
    _btn("INTERNET", "mdi:web"),
    _btn("MIRRORING", "mdi:cellphone-wireless"),
    # Number pad (disabled by default to keep the device page tidy)
    *(_btn(f"DIGIT_{n}", f"mdi:numeric-{n}", enabled=False) for n in range(10)),
    _btn("DOT", "mdi:circle-small", enabled=False),
)


async def async_setup_entry(
    hass: HomeAssistant,
    config_entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the button entities."""
    coordinator: PanasonicUBCoordinator = hass.data[DOMAIN][config_entry.entry_id]
    async_add_entities(
        PanasonicRemoteButton(coordinator, config_entry, description)
        for description in BUTTONS
    )


class PanasonicRemoteButton(CoordinatorEntity[PanasonicUBCoordinator], ButtonEntity):
    """A single remote key exposed as a button."""

    entity_description: PanasonicButtonDescription
    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: PanasonicUBCoordinator,
        config_entry: ConfigEntry,
        description: PanasonicButtonDescription,
    ) -> None:
        """Initialize the button."""
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_unique_id = f"{config_entry.entry_id}_{description.key}"
        self._attr_device_info = device_info_for(config_entry)

    @property
    def available(self) -> bool:
        """Power on must work while the player is off/unreachable; others need a link."""
        if self.entity_description.command == "POWER_ON":
            return True
        return super().available

    async def async_press(self) -> None:
        """Send the key to the player."""
        api = self.coordinator.api
        command = self.entity_description.command

        if command == "POWER_ON":
            ok = await api.turn_on()  # Wake-on-LAN + RC_POWERON
        else:
            ok = await api.send_key(command)

        if not ok:
            _LOGGER.warning("Player did not accept %s", command)
            return

        if command in ("POWER_ON", "POWER_OFF", "PLAY", "PAUSE", "STOP", "OPEN_CLOSE"):
            await self.coordinator.async_request_refresh()
