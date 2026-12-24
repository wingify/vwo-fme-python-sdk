# Copyright 2024-2026 Wingify Software Pvt. Ltd.
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#    http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Unit tests for SDK init lifecycle status, on_status, polling, and batching."""

import unittest
from unittest.mock import patch

from tests.data.dummy_test_data_reader import settings_files
from wingify.enums.sdk_status_code_enum import SdkStatusCodeEnum
from wingify.services.settings_manager import SettingsManager
from wingify.wingify import Wingify, init
from wingify.wingify_builder import WingifyBuilder
from wingify.wingify_client import WingifyClient


class WingifyInitStatusTest(unittest.TestCase):
    """Tests for init lifecycle status and failed-init side effects."""

    def setUp(self):
        self._reset_singletons()

    def tearDown(self):
        builder = Wingify.wingify_builder
        if builder is not None:
            builder.stop_polling()
        instance = Wingify.instance
        if instance is not None:
            queue = getattr(instance, "batch_event_queue", None)
            if queue is not None:
                queue.discard_queued_events()
        self._reset_singletons()

    def _reset_singletons(self):
        Wingify.instance = None
        Wingify.wingify_builder = None
        WingifyClient._client_instance = None
        SettingsManager._instance = None

    def _options(self, **extra):
        options = {"sdk_key": "test-sdk-key", "account_id": "123456"}
        options.update(extra)
        return options

    def test_successful_init_notifies_initializing_then_initialized(self):
        statuses = []
        settings = settings_files.get("BASIC_ROLLOUT_SETTINGS")
        with patch.object(WingifyBuilder, "get_settings", return_value=settings), patch(
            "wingify.packages.network_layer.manager.network_manager.NetworkManager.post",
            return_value=None,
        ), patch("wingify.wingify.send_sdk_init_event"), patch(
            "wingify.wingify.send_sdk_usage_stats_event"
        ):
            client = init(self._options(on_status=statuses.append, poll_interval=60_000))

        self.assertIsNotNone(client)
        self.assertEqual(
            statuses,
            [
                SdkStatusCodeEnum.SDK_INITIALIZING.value,
                SdkStatusCodeEnum.SDK_INITIALIZED.value,
            ],
        )
        self.assertEqual(client.get_status(), SdkStatusCodeEnum.SDK_INITIALIZED)

    def test_invalid_settings_returns_client_with_init_failed(self):
        statuses = []
        with patch.object(WingifyBuilder, "get_settings", return_value={}), patch(
            "wingify.packages.network_layer.manager.network_manager.NetworkManager.post",
            return_value=None,
        ):
            client = init(self._options(on_status=statuses.append))

        self.assertIsNotNone(client)
        self.assertEqual(
            statuses,
            [
                SdkStatusCodeEnum.SDK_INITIALIZING.value,
                SdkStatusCodeEnum.SDK_INIT_FAILED.value,
            ],
        )
        self.assertEqual(client.get_status(), SdkStatusCodeEnum.SDK_INIT_FAILED)

    def test_missing_sdk_key_returns_none_and_notifies_failed(self):
        statuses = []
        client = init({"account_id": "123456", "on_status": statuses.append})

        self.assertIsNone(client)
        self.assertEqual(
            statuses,
            [
                SdkStatusCodeEnum.SDK_INITIALIZING.value,
                SdkStatusCodeEnum.SDK_INIT_FAILED.value,
            ],
        )

    def test_missing_account_id_returns_none_and_notifies_failed(self):
        statuses = []
        client = init({"sdk_key": "test-sdk-key", "on_status": statuses.append})

        self.assertIsNone(client)
        self.assertEqual(
            statuses,
            [
                SdkStatusCodeEnum.SDK_INITIALIZING.value,
                SdkStatusCodeEnum.SDK_INIT_FAILED.value,
            ],
        )

    def test_on_status_exception_does_not_abort_init(self):
        def boom(_status):
            raise RuntimeError("callback failed")

        with patch.object(WingifyBuilder, "get_settings", return_value={}), patch(
            "wingify.packages.network_layer.manager.network_manager.NetworkManager.post",
            return_value=None,
        ):
            client = init(self._options(on_status=boom))

        self.assertIsNotNone(client)
        self.assertEqual(client.get_status(), SdkStatusCodeEnum.SDK_INIT_FAILED)

    def test_failed_client_setup_does_not_send_init_or_usage_events(self):
        settings = settings_files.get("BASIC_ROLLOUT_SETTINGS")
        with patch.object(
            SettingsManager, "fetch_settings_and_cache_in_storage", return_value=settings
        ), patch(
            "wingify.wingify_client.UrlService", side_effect=RuntimeError("url setup failed")
        ), patch(
            "wingify.packages.network_layer.manager.network_manager.NetworkManager.post",
            return_value=None,
        ), patch(
            "wingify.utils.debugger_service_util.send_debug_event_to_vwo"
        ), patch(
            "wingify.wingify.send_sdk_init_event"
        ) as mock_init_event, patch(
            "wingify.wingify.send_sdk_usage_stats_event"
        ) as mock_usage_event:
            client = init(self._options())

        self.assertIsNotNone(client)
        self.assertEqual(client.get_status(), SdkStatusCodeEnum.SDK_INIT_FAILED)
        self.assertTrue(client.is_settings_valid_on_init)
        mock_init_event.assert_not_called()
        mock_usage_event.assert_not_called()

    def test_failed_init_does_not_start_polling(self):
        with patch.object(WingifyBuilder, "get_settings", return_value={}), patch(
            "wingify.packages.network_layer.manager.network_manager.NetworkManager.post",
            return_value=None,
        ):
            client = init(self._options(poll_interval=1000))

        self.assertEqual(client.get_status(), SdkStatusCodeEnum.SDK_INIT_FAILED)
        builder = Wingify.wingify_builder
        self.assertTrue(builder.is_polling_stopped)
        self.assertIsNone(builder.poll_timer)

    def test_init_polling_does_not_start_timer_before_build(self):
        builder = WingifyBuilder(self._options(poll_interval=1000))
        builder.init_polling()

        self.assertTrue(builder.is_valid_poll_interval_passed_from_init)
        self.assertIsNone(builder.poll_timer)
        self.assertFalse(builder.is_polling_stopped)

    def test_successful_init_starts_polling_after_build(self):
        settings = settings_files.get("BASIC_ROLLOUT_SETTINGS")
        with patch.object(WingifyBuilder, "get_settings", return_value=settings), patch(
            "wingify.packages.network_layer.manager.network_manager.NetworkManager.post",
            return_value=None,
        ), patch("wingify.wingify.send_sdk_init_event"), patch(
            "wingify.wingify.send_sdk_usage_stats_event"
        ):
            client = init(self._options(poll_interval=60_000))

        self.assertEqual(client.get_status(), SdkStatusCodeEnum.SDK_INITIALIZED)
        builder = Wingify.wingify_builder
        self.assertFalse(builder.is_polling_stopped)
        self.assertIsNotNone(builder.poll_timer)

    def test_failed_init_does_not_start_batching(self):
        with patch.object(WingifyBuilder, "get_settings", return_value={}), patch(
            "wingify.packages.network_layer.manager.network_manager.NetworkManager.post",
            return_value=None,
        ):
            client = init(
                self._options(
                    batch_event_data={
                        "events_per_request": 10,
                        "request_time_interval": 600,
                    }
                )
            )

        self.assertEqual(client.get_status(), SdkStatusCodeEnum.SDK_INIT_FAILED)
        self.assertIsNone(client.batch_event_queue)

    def test_update_settings_after_failed_init_marks_client_initialized(self):
        settings = settings_files.get("BASIC_ROLLOUT_SETTINGS")
        with patch.object(WingifyBuilder, "get_settings", return_value={}), patch(
            "wingify.packages.network_layer.manager.network_manager.NetworkManager.post",
            return_value=None,
        ):
            client = init(self._options(poll_interval=60_000))

        self.assertEqual(client.get_status(), SdkStatusCodeEnum.SDK_INIT_FAILED)
        self.assertFalse(client.is_settings_valid)

        with patch(
            "wingify.packages.network_layer.manager.network_manager.NetworkManager.post",
            return_value=None,
        ):
            client.update_settings(settings, is_via_webhook=True)

        self.assertEqual(client.get_status(), SdkStatusCodeEnum.SDK_INITIALIZED)
        self.assertTrue(client.is_settings_valid)
        self.assertTrue(client.original_settings)
        self.assertIs(WingifyClient.get_instance(), client)
        builder = Wingify.wingify_builder
        self.assertTrue(builder.is_polling_stopped)
        self.assertIsNone(builder.poll_timer)

    def test_invalid_update_settings_keeps_init_failed_status(self):
        with patch.object(WingifyBuilder, "get_settings", return_value={}), patch(
            "wingify.packages.network_layer.manager.network_manager.NetworkManager.post",
            return_value=None,
        ):
            client = init(self._options())

        self.assertEqual(client.get_status(), SdkStatusCodeEnum.SDK_INIT_FAILED)

        with patch(
            "wingify.packages.network_layer.manager.network_manager.NetworkManager.post",
            return_value=None,
        ), patch(
            "wingify.utils.debugger_service_util.send_debug_event_to_vwo"
        ):
            client.update_settings({"invalid": True}, is_via_webhook=True)

        self.assertEqual(client.get_status(), SdkStatusCodeEnum.SDK_INIT_FAILED)
        self.assertFalse(client.is_settings_valid)


if __name__ == "__main__":
    unittest.main()
