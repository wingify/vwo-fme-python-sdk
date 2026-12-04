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

"""E2E tests for Force Users on Rollout and Personalize rules."""

import copy
import sys
import os
import unittest
from unittest.mock import MagicMock, patch

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

from vwo import init
from wingify.utils.uuid_util import get_uuid


ACCOUNT_ID = "12345"
SDK_KEY = "test-sdk-key"

FORCED_ON_USER = "forced_on_user"
FORCED_OFF_USER = "forced_off_user"
NORMAL_USER = "normal_user"
PERSONALIZE_FORCED_USER = "personalize_forced_user"


def _hashed(user_id: str) -> str:
    return get_uuid(user_id, ACCOUNT_ID)


def _variables(string_value: str):
    return [
        {"id": 1, "type": "integer", "value": 10, "key": "int"},
        {"id": 2, "type": "double", "value": 20.01, "key": "float"},
        {"id": 3, "type": "string", "value": string_value, "key": "string"},
        {"id": 4, "type": "boolean", "value": False, "key": "boolean"},
        {"id": 5, "type": "json", "value": {"name": "VWO"}, "key": "json"},
    ]


def _rollout_force_settings(
    *,
    traffic_weight: float = 0,
    audience_segments=None,
    whitelisted_segments=None,
):
    """
    Build rollout settings for Force Users scenarios.

    Default traffic is 0% so only Force On users should receive the experience.
    """
    if audience_segments is None:
        audience_segments = {}
    return {
        "version": 1,
        "sdkKey": SDK_KEY,
        "accountId": int(ACCOUNT_ID),
        "features": [
            {
                "status": "ON",
                "name": "Feature1",
                "impactCampaign": {},
                "rules": [
                    {
                        "ruleKey": "rolloutRule1",
                        "type": "FLAG_ROLLOUT",
                        "variationId": 1,
                        "campaignId": 1,
                    }
                ],
                "type": "FEATURE_FLAG",
                "metrics": [
                    {
                        "identifier": "custom1",
                        "mca": -1,
                        "id": 1,
                        "type": "REVENUE_TRACKING",
                    }
                ],
                "id": 1,
                "key": "feature1",
            }
        ],
        "campaigns": [
            {
                "status": "RUNNING",
                "variations": [
                    {
                        "variables": _variables("forced-rollout"),
                        "name": "Rollout-rule-1",
                        "segments": audience_segments,
                        "whitelistedSegments": whitelisted_segments or {},
                        "id": 1,
                        "weight": traffic_weight,
                    }
                ],
                "segments": {},
                "type": "FLAG_ROLLOUT",
                "isForcedVariationEnabled": True,
                "id": 1,
                "key": "feature1_rolloutRule1",
                "name": "feature1_rolloutRule1",
            }
        ],
    }


def _personalize_force_settings(*, whitelisted_segments=None, traffic_weight: float = 0):
    return {
        "version": 1,
        "sdkKey": SDK_KEY,
        "accountId": int(ACCOUNT_ID),
        "features": [
            {
                "status": "ON",
                "name": "Feature1",
                "impactCampaign": {},
                "rules": [
                    {
                        "ruleKey": "personalizeRule1",
                        "type": "FLAG_PERSONALIZE",
                        "variationId": 1,
                        "campaignId": 1,
                    }
                ],
                "type": "FEATURE_FLAG",
                "metrics": [
                    {
                        "identifier": "custom1",
                        "mca": -1,
                        "id": 1,
                        "type": "REVENUE_TRACKING",
                    }
                ],
                "id": 1,
                "key": "feature1",
            }
        ],
        "campaigns": [
            {
                "status": "RUNNING",
                "variations": [
                    {
                        "variables": _variables("forced-personalize"),
                        "name": "Personalize-rule-1",
                        "segments": {
                            "or": [{"custom_variable": {"price": "999"}}]
                        },
                        "whitelistedSegments": whitelisted_segments or {},
                        "id": 1,
                        "weight": traffic_weight,
                    }
                ],
                "segments": {},
                "type": "FLAG_PERSONALIZE",
                "isForcedVariationEnabled": True,
                "id": 1,
                "key": "feature1_personalizeRule1",
                "name": "feature1_personalizeRule1",
            }
        ],
    }


class ForceUsersGetFlagTest(unittest.TestCase):
    """get_flag coverage for Rollout Force On / Force Off and Personalize Force On."""

    def _init_client(self, settings):
        mock_response = MagicMock(
            status_code=200,
            headers={"Content-Type": "application/json"},
            json=lambda: {},
        )
        self._patches = [
            patch(
                "vwo.vwo_builder.VWOBuilder.get_settings",
                return_value=copy.deepcopy(settings),
            ),
            patch(
                "vwo.vwo_builder.VWOBuilder.update_poll_interval_and_check_and_poll",
                return_value=None,
            ),
            patch("requests.Session.post", return_value=mock_response),
            patch(
                "wingify.packages.network_layer.manager.network_manager.NetworkManager.post",
                return_value=None,
            ),
        ]
        for p in self._patches:
            p.start()
        return init({"sdk_key": SDK_KEY, "account_id": ACCOUNT_ID})

    def tearDown(self):
        for p in getattr(self, "_patches", []):
            p.stop()

    def test_rollout_force_on_bypasses_zero_traffic(self):
        settings = _rollout_force_settings(
            traffic_weight=0,
            whitelisted_segments={"or": [{"user": _hashed(FORCED_ON_USER)}]},
        )
        client = self._init_client(settings)

        forced_flag = client.get_flag("feature1", {"id": FORCED_ON_USER})
        normal_flag = client.get_flag("feature1", {"id": NORMAL_USER})

        self.assertTrue(forced_flag.is_enabled())
        self.assertEqual(forced_flag.get_variable("string", ""), "forced-rollout")
        self.assertFalse(normal_flag.is_enabled())

    def test_rollout_force_on_bypasses_failed_audience(self):
        settings = _rollout_force_settings(
            traffic_weight=100,
            audience_segments={"or": [{"custom_variable": {"price": "999"}}]},
            whitelisted_segments={"or": [{"user": _hashed(FORCED_ON_USER)}]},
        )
        client = self._init_client(settings)

        forced_flag = client.get_flag(
            "feature1",
            {"id": FORCED_ON_USER, "custom_variables": {"price": 1}},
        )
        normal_flag = client.get_flag(
            "feature1",
            {"id": NORMAL_USER, "custom_variables": {"price": 1}},
        )

        self.assertTrue(forced_flag.is_enabled())
        self.assertFalse(normal_flag.is_enabled())

    def test_rollout_force_off_hard_excludes_user(self):
        settings = _rollout_force_settings(
            traffic_weight=100,
            whitelisted_segments={
                "or": [
                    {"user": _hashed(FORCED_ON_USER)},
                    {"not": {"or": [{"user": _hashed(FORCED_OFF_USER)}]}},
                ]
            },
        )
        client = self._init_client(settings)

        forced_off_flag = client.get_flag("feature1", {"id": FORCED_OFF_USER})
        normal_flag = client.get_flag("feature1", {"id": NORMAL_USER})
        forced_on_flag = client.get_flag("feature1", {"id": FORCED_ON_USER})

        self.assertFalse(forced_off_flag.is_enabled())
        self.assertTrue(normal_flag.is_enabled())
        self.assertTrue(forced_on_flag.is_enabled())

    def test_personalize_force_on_bypasses_audience_and_traffic(self):
        settings = _personalize_force_settings(
            traffic_weight=0,
            whitelisted_segments={"or": [{"user": _hashed(PERSONALIZE_FORCED_USER)}]},
        )
        client = self._init_client(settings)

        forced_flag = client.get_flag(
            "feature1",
            {
                "id": PERSONALIZE_FORCED_USER,
                "custom_variables": {"price": 1},
            },
        )
        normal_flag = client.get_flag(
            "feature1",
            {"id": NORMAL_USER, "custom_variables": {"price": 1}},
        )

        self.assertTrue(forced_flag.is_enabled())
        self.assertEqual(
            forced_flag.get_variable("string", ""), "forced-personalize"
        )
        self.assertFalse(normal_flag.is_enabled())

    def test_rollout_force_off_only_uses_audience_for_other_users(self):
        settings = _rollout_force_settings(
            traffic_weight=100,
            audience_segments={"or": [{"custom_variable": {"country": "US"}}]},
            whitelisted_segments={
                "and": [
                    {"not": {"or": [{"user": _hashed(FORCED_OFF_USER)}]}}
                ]
            },
        )
        client = self._init_client(settings)

        failing = client.get_flag(
            "feature1",
            {"id": NORMAL_USER, "custom_variables": {"country": "IN"}},
        )
        passing = client.get_flag(
            "feature1",
            {"id": NORMAL_USER, "custom_variables": {"country": "US"}},
        )
        excluded = client.get_flag(
            "feature1",
            {"id": FORCED_OFF_USER, "custom_variables": {"country": "US"}},
        )

        self.assertFalse(failing.is_enabled())
        self.assertTrue(passing.is_enabled())
        self.assertEqual(passing.get_variable("string", ""), "forced-rollout")
        self.assertFalse(excluded.is_enabled())

    def test_personalize_not_only_does_not_force_other_users(self):
        settings = _personalize_force_settings(
            traffic_weight=100,
            whitelisted_segments={
                "not": {"or": [{"user": _hashed(FORCED_OFF_USER)}]}
            },
        )
        client = self._init_client(settings)

        other = client.get_flag("feature1", {"id": NORMAL_USER})
        matching_audience = client.get_flag(
            "feature1",
            {"id": NORMAL_USER, "custom_variables": {"price": "999"}},
        )

        self.assertFalse(other.is_enabled())
        self.assertTrue(matching_audience.is_enabled())
        self.assertEqual(
            matching_audience.get_variable("string", ""), "forced-personalize"
        )

    def test_personalize_force_on_still_works_beside_not(self):
        settings = _personalize_force_settings(
            traffic_weight=0,
            whitelisted_segments={
                "and": [
                    {"not": {"or": [{"user": _hashed(FORCED_OFF_USER)}]}},
                    {"or": [{"user": _hashed(PERSONALIZE_FORCED_USER)}]},
                ]
            },
        )
        client = self._init_client(settings)

        forced = client.get_flag(
            "feature1",
            {
                "id": PERSONALIZE_FORCED_USER,
                "custom_variables": {"price": 1},
            },
        )
        other = client.get_flag(
            "feature1",
            {"id": NORMAL_USER, "custom_variables": {"price": 1}},
        )

        self.assertTrue(forced.is_enabled())
        self.assertEqual(forced.get_variable("string", ""), "forced-personalize")
        self.assertFalse(other.is_enabled())


if __name__ == "__main__":
    unittest.main()
