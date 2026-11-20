# This file is part of ts_m2gui.
#
# Developed for the Vera C. Rubin Observatory Telescope and Site Systems.
# This product includes software developed by the LSST Project
# (https://www.lsst.org).
# See the COPYRIGHT file at the top-level directory of this distribution
# for details of code ownership.
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program. If not, see <https://www.gnu.org/licenses/>.

import asyncio
import logging

import pytest
import pytest_asyncio
from PySide6.QtCore import Qt
from pytestqt.qtbot import QtBot
from qasync import QApplication

from lsst.ts.guitool import (
    LOG_LEVEL_MAXIMUM,
    LOG_LEVEL_MINIMUM,
    POINT_SIZE_MAXIMUM,
    POINT_SIZE_MINIMUM,
    PORT_MAXIMUM,
    PORT_MINIMUM,
    REFRESH_FREQUENCY_MAXIMUM,
    REFRESH_FREQUENCY_MINIMUM,
    TIMEOUT_MINIMUM,
)
from lsst.ts.m2gui import Model
from lsst.ts.m2gui.controltab import TabSettings


@pytest_asyncio.fixture
async def widget(qtbot: QtBot) -> TabSettings:
    widget = TabSettings("Settings", Model(logging.getLogger()))
    qtbot.addWidget(widget)

    # Qt processes the pending timeouts outside the asyncio loop after a test
    widget._timer.stop()

    return widget


def test_init(widget: TabSettings) -> None:
    controller = widget.model.controller
    assert widget._settings["host"].text() == controller.host
    assert widget._settings["port_command"].value() == controller.port_command
    assert widget._settings["port_telemetry"].value() == controller.port_telemetry
    assert widget._settings["timeout_connection"].value() == controller.timeout_connection

    assert widget._settings["enable_lut_temperature"].isChecked() is False
    assert widget._settings["use_external_elevation_angle"].isChecked() is False
    assert widget._settings["enable_angle_comparison"].isChecked() is False
    assert widget._settings["max_angle_difference"].value() == 2.0

    assert widget._settings["ilc_retry_times"].value() == widget.model.ilc_retry_times
    assert widget._settings["ilc_timeout"].value() == widget.model.ilc_timeout

    assert widget._settings["log_level"].value() == widget.model.log.level
    assert widget._settings["refresh_frequency"].value() == int(1000 / widget.model.duration_refresh)

    app = QApplication.instance()
    assert widget._settings["point_size"].value() == app.font().pointSize()

    for port in ("port_command", "port_telemetry"):
        assert widget._settings[port].minimum() == PORT_MINIMUM
        assert widget._settings[port].maximum() == PORT_MAXIMUM

    assert widget._settings["timeout_connection"].minimum() == TIMEOUT_MINIMUM

    assert widget._settings["log_level"].minimum() == LOG_LEVEL_MINIMUM
    assert widget._settings["log_level"].maximum() == LOG_LEVEL_MAXIMUM

    line_edit = widget._settings["host"]
    font_metrics = line_edit.fontMetrics()
    assert line_edit.minimumWidth() == font_metrics.boundingRect(line_edit.text()).width() + 20

    assert widget._settings["refresh_frequency"].minimum() == REFRESH_FREQUENCY_MINIMUM
    assert widget._settings["refresh_frequency"].maximum() == REFRESH_FREQUENCY_MAXIMUM

    assert widget._settings["point_size"].minimum() == POINT_SIZE_MINIMUM
    assert widget._settings["point_size"].maximum() == POINT_SIZE_MAXIMUM


@pytest.mark.asyncio
async def test_callback_use_external_elevation_angle(widget: TabSettings) -> None:
    # Use the external elevation angle
    widget._callback_use_external_elevation_angle(Qt.CheckState.Checked.value)
    await asyncio.sleep(1)

    assert widget._settings["enable_angle_comparison"].isChecked() is True
    assert widget._settings["enable_angle_comparison"].isEnabled() is False

    # Use the internal elevation angle
    widget._callback_use_external_elevation_angle(Qt.CheckState.Unchecked.value)
    await asyncio.sleep(1)

    assert widget._settings["enable_angle_comparison"].isEnabled() is True


@pytest.mark.asyncio
async def test_callback_apply_host(qtbot: QtBot, widget: TabSettings) -> None:
    widget._settings["host"].setText("newHost")
    widget._settings["port_command"].setValue(1)
    widget._settings["port_telemetry"].setValue(2)
    widget._settings["timeout_connection"].setValue(3)

    qtbot.mouseClick(widget._button_apply_host, Qt.LeftButton)

    # Sleep so the event loop can access CPU to handle the signal
    await asyncio.sleep(1)

    controller = widget.model.controller
    assert controller.host == "newHost"
    assert controller.port_command == 1
    assert controller.port_telemetry == 2
    assert controller.timeout_connection == 3


@pytest.mark.asyncio
async def test_callback_apply_ilc(qtbot: QtBot, widget: TabSettings) -> None:
    widget._settings["ilc_retry_times"].setValue(10)
    widget._settings["ilc_timeout"].setValue(30.15)

    qtbot.mouseClick(widget._button_apply_ilc, Qt.LeftButton)

    # Sleep so the event loop can access CPU to handle the signal
    await asyncio.sleep(1)

    assert widget.model.ilc_retry_times == 10
    assert widget.model.ilc_timeout == 30.15


@pytest.mark.asyncio
async def test_callback_apply_general(qtbot: QtBot, widget: TabSettings) -> None:
    widget._settings["log_level"].setValue(11)
    widget._settings["refresh_frequency"].setValue(5)
    widget._settings["point_size"].setValue(12)

    qtbot.mouseClick(widget._button_apply_general, Qt.LeftButton)

    # Sleep so the event loop can access CPU to handle the signal
    await asyncio.sleep(1)

    assert widget.model.log.level == 11
    assert widget.model.duration_refresh == 200

    app = QApplication.instance()
    assert app.font().pointSize() == 12


@pytest.mark.asyncio
async def test_callback_signal_config_temperature_offset(widget: TabSettings) -> None:
    offset = 10.1
    widget.model.signal_config.temperature_offset.emit(offset)

    # Sleep so the event loop can access CPU to handle the signal
    await asyncio.sleep(1)

    assert widget._settings["lut_temperature_ref"].value() == offset
