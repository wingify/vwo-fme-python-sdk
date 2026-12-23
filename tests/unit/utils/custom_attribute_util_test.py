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

import copy
import os
import sys
import unittest
from unittest.mock import MagicMock, patch

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..")))

from wingify import init
from wingify.enums.campaign_type_enum import CampaignTypeEnum
from wingify.enums.event_enum import EventEnum
from wingify.models.campaign.campaign_model import CampaignModel
from wingify.models.campaign.feature_model import FeatureModel
from wingify.models.campaign.impact_campaign_model import ImpactCampaignModel
from wingify.models.campaign.variation_model import VariationModel
from wingify.models.settings.settings_model import SettingsModel
from wingify.models.user.context_model import ContextModel
from wingify.packages.logger.core.log_manager import LogManager
from wingify.packages.network_layer.manager.network_manager import NetworkManager
from wingify.packages.segmentation_evaluator.core.segmentation_manager import (
    SegmentationManager,
)
from wingify.packages.segmentation_evaluator.evaluators.segment_evaluator import (
    SegmentEvaluator,
)
from wingify.services.campaign_decision_service import CampaignDecisionService
from wingify.services.settings_manager import SettingsManager
from wingify.services.storage_service import StorageService
from wingify.utils.gateway_service_util import add_is_gateway_service_required_flag
from wingify.constants.Constants import Constants
from wingify.utils.holdout_util import get_matched_holdouts
from wingify.utils.network_util import get_track_user_payload_data
from wingify.utils.rule_evaluation_util import evaluate_rule
from wingify.utils.uuid_util import get_uuid
from wingify.wingify_client import WingifyClient


def _base_settings(**extra):
    data = {
        "accountId": 1,
        "sdkKey": "sdk",
        "version": 1,
        "features": [],
        "campaigns": [],
    }
    data.update(extra)
    return data


def _context(payload):
    with patch.object(SettingsManager, "get_instance") as manager:
        manager.return_value.get_account_id.return_value = "1"
        return ContextModel(payload)


class CustomAttributeTest(unittest.TestCase):
    def setUp(self):
        self._previous_client = WingifyClient._client_instance
        WingifyClient._client_instance = None
        SegmentationManager._instance = None

    def tearDown(self):
        WingifyClient._client_instance = self._previous_client
        SegmentationManager._instance = None

    def test_custom_attributes_accepted_on_context(self):
        context = _context(
            {
                "id": "user-1",
                "custom_attributes": {"plan": "gold", "tier": "enterprise"},
            }
        )

        self.assertEqual(
            context.get_custom_attributes(),
            {"plan": "gold", "tier": "enterprise"},
        )

    def test_custom_attribute_operators_match_custom_variables(self):
        evaluator = SegmentEvaluator()
        context = _context({"id": "user-1"})
        context.set_custom_attributes({"age": "21", "plan": "Gold"})
        evaluator.context = context

        self.assertTrue(
            evaluator.is_segmentation_valid(
                {"custom_attribute": {"plan": "lower(gold)"}}, {}
            )
        )
        self.assertTrue(
            evaluator.is_segmentation_valid(
                {"custom_attribute": {"age": "gt(18)"}}, {}
            )
        )
        self.assertFalse(
            evaluator.is_segmentation_valid(
                {"custom_attribute": {"plan": "silver"}}, {}
            )
        )
        self.assertFalse(
            evaluator.is_segmentation_valid(
                {"custom_variable": {"plan": "Gold"}}, {}
            )
        )

    def test_custom_attribute_inlist_uses_list_id(self):
        evaluator = SegmentEvaluator()
        context = _context({"id": "user-1"})
        context.set_custom_attributes({"plan": "gold"})
        evaluator.context = context

        with patch(
            "wingify.packages.segmentation_evaluator.evaluators.segment_operand_evaluator.get_from_gateway_service",
            return_value=True,
        ) as gateway, patch(
            "wingify.packages.segmentation_evaluator.evaluators.segment_operand_evaluator.SettingsManager"
        ) as manager:
            manager.get_instance.return_value.account_id = "1"
            manager.get_instance.return_value.sdk_key = "sdk"
            matched = evaluator.is_segmentation_valid(
                {"custom_attribute": {"plan": "inlist(list-1)"}}, {}
            )

        self.assertTrue(matched)
        query_params = gateway.call_args[0][0]
        self.assertEqual(query_params["listId"], "list-1")
        self.assertEqual(query_params["attribute"], "gold")

    def test_custom_attribute_and_or_not_conditions(self):
        evaluator = SegmentEvaluator()
        context = _context({"id": "user-1"})
        context.set_custom_attributes({"plan": "gold", "tier": "enterprise", "age": "21"})
        evaluator.context = context

        # AND: both custom attributes must match
        self.assertTrue(
            evaluator.is_segmentation_valid(
                {
                    "and": [
                        {"custom_attribute": {"plan": "gold"}},
                        {"custom_attribute": {"tier": "enterprise"}},
                    ]
                },
                {},
            )
        )
        self.assertFalse(
            evaluator.is_segmentation_valid(
                {
                    "and": [
                        {"custom_attribute": {"plan": "gold"}},
                        {"custom_attribute": {"tier": "starter"}},
                    ]
                },
                {},
            )
        )

        # OR: either custom attribute can match
        self.assertTrue(
            evaluator.is_segmentation_valid(
                {
                    "or": [
                        {"custom_attribute": {"plan": "silver"}},
                        {"custom_attribute": {"tier": "enterprise"}},
                    ]
                },
                {},
            )
        )
        # Custom variable values are passed in separately and can satisfy the same OR
        self.assertTrue(
            evaluator.is_segmentation_valid(
                {
                    "or": [
                        {"custom_attribute": {"plan": "silver"}},
                        {"custom_variable": {"age": "18"}},
                    ]
                },
                {"age": "18"},
            )
        )
        self.assertFalse(
            evaluator.is_segmentation_valid(
                {
                    "or": [
                        {"custom_attribute": {"plan": "silver"}},
                        {"custom_variable": {"age": "18"}},
                    ]
                },
                {"age": "21"},
            )
        )
        self.assertFalse(
            evaluator.is_segmentation_valid(
                {
                    "or": [
                        {"custom_attribute": {"plan": "silver"}},
                        {"custom_attribute": {"tier": "starter"}},
                    ]
                },
                {},
            )
        )

        # NOT: invert a custom attribute match
        self.assertTrue(
            evaluator.is_segmentation_valid(
                {"not": {"custom_attribute": {"plan": "free"}}},
                {},
            )
        )
        self.assertFalse(
            evaluator.is_segmentation_valid(
                {"not": {"custom_attribute": {"plan": "gold"}}},
                {},
            )
        )

        # Nested AND + OR + NOT
        self.assertTrue(
            evaluator.is_segmentation_valid(
                {
                    "and": [
                        {
                            "or": [
                                {"custom_attribute": {"plan": "gold"}},
                                {"custom_attribute": {"plan": "silver"}},
                            ]
                        },
                        {"not": {"custom_attribute": {"tier": "starter"}}},
                    ]
                },
                {},
            )
        )

    def _rollout(self, segments):
        variation = VariationModel(
            1, segments, 100, "Rollout", [], 0, 0, "k", "rule", "FLAG_ROLLOUT"
        )
        return CampaignModel(
            4,
            False,
            {},
            [variation],
            "RUNNING",
            "FLAG_ROLLOUT",
            "featureFlag4_rolloutRule1",
            False,
            "Feature Flag 4 : Rollout",
            rule_key="rolloutRule1",
        )

    def _prepare_segmentation(self, context):
        manager = SegmentationManager.get_instance()
        manager.attach_evaluator()
        manager.evaluator.context = context

    def test_passing_pre_segment_adds_custom_attributes_to_variation_shown(self):
        context = _context({"id": "user-1", "custom_variables": {"age": "18"}})
        context.set_custom_attributes({"plan": "gold"})
        context.set_post_segmentation_variables(["age"])
        self._prepare_segmentation(context)

        with patch("wingify.services.campaign_decision_service.LogManager") as log_manager:
            log_manager.get_instance.return_value = MagicMock()
            passed = CampaignDecisionService().get_pre_segmentation_decision(
                self._rollout({"or": [{"custom_attribute": {"plan": "gold"}}]}),
                context,
            )

        self.assertTrue(passed)
        self.assertIn("plan", context.get_post_segmentation_variables())
        self.assertIn("age", context.get_post_segmentation_variables())

        settings = SettingsModel(_base_settings())
        with patch("wingify.utils.network_util.LogManager") as log_manager, patch.object(
            SettingsManager, "get_instance"
        ) as manager:
            manager.return_value.get_account_id.return_value = "1"
            manager.return_value.get_sdk_key.return_value = "sdk"
            log_manager.get_instance.return_value = MagicMock()
            payload = get_track_user_payload_data(
                settings, EventEnum.VARIATION_SHOWN.value, 4, 1, context
            )

        props = payload["d"]["visitor"]["props"]
        self.assertEqual(props["plan"], "gold")
        self.assertEqual(props["age"], "18")

    def test_failing_pre_segment_does_not_add_custom_attributes(self):
        context = _context({"id": "user-1"})
        context.set_custom_attributes({"plan": "silver"})
        self._prepare_segmentation(context)

        with patch("wingify.services.campaign_decision_service.LogManager") as log_manager:
            log_manager.get_instance.return_value = MagicMock()
            passed = CampaignDecisionService().get_pre_segmentation_decision(
                self._rollout({"or": [{"custom_attribute": {"plan": "gold"}}]}),
                context,
            )

        self.assertFalse(passed)
        self.assertEqual(context.get_post_segmentation_variables(), [])

    def test_empty_segment_adds_every_custom_attribute(self):
        context = _context({"id": "user-1"})
        context.set_custom_attributes({"plan": "gold", "tier": "enterprise"})
        self._prepare_segmentation(context)

        with patch("wingify.services.campaign_decision_service.LogManager") as log_manager:
            log_manager.get_instance.return_value = MagicMock()
            passed = CampaignDecisionService().get_pre_segmentation_decision(
                self._rollout({}),
                context,
            )

        self.assertTrue(passed)
        self.assertEqual(
            context.get_post_segmentation_variables(),
            ["plan", "tier"],
        )

    def _variation_shown_props(self, context):
        settings = SettingsModel(_base_settings())
        with patch("wingify.utils.network_util.LogManager") as log_manager, patch.object(
            SettingsManager, "get_instance"
        ) as manager:
            manager.return_value.get_account_id.return_value = "1"
            manager.return_value.get_sdk_key.return_value = "sdk"
            log_manager.get_instance.return_value = MagicMock()
            payload = get_track_user_payload_data(
                settings, EventEnum.VARIATION_SHOWN.value, 4, 1, context
            )
        return payload["d"]["visitor"]["props"]

    def test_shared_key_sends_custom_variable_value(self):
        context = _context(
            {
                "id": "user-1",
                "custom_variables": {"plan": "free", "age": "18"},
                "custom_attributes": {"plan": "gold", "tier": "enterprise"},
            }
        )
        context.set_post_segmentation_variables(["plan", "age", "tier"])

        props = self._variation_shown_props(context)
        self.assertEqual(props["plan"], "free")
        self.assertEqual(props["age"], "18")
        self.assertEqual(props["tier"], "enterprise")

    def _holdout_result(self, context, percent_traffic, segments):
        settings = SettingsModel(
            _base_settings(
                holdouts=[
                    {
                        "id": 9,
                        "name": "holdout-1",
                        "isGlobal": True,
                        "percentTraffic": percent_traffic,
                        "featureIds": [4],
                        "segments": segments,
                    }
                ]
            )
        )
        feature = FeatureModel(4, [], "ON", "featureFlag4", [], None, "FEATURE_FLAG", "Feature Flag 4")

        with patch("wingify.utils.holdout_util.LogManager") as log_manager, patch(
            "wingify.utils.network_util.SettingsManager"
        ) as manager:
            log_manager.get_instance.return_value = MagicMock()
            manager.get_instance.return_value.get_account_id.return_value = "1"
            manager.get_instance.return_value.get_sdk_key.return_value = "sdk"
            return get_matched_holdouts(settings, feature, context)

    def test_in_holdout_sends_custom_attributes_on_variation_shown(self):
        context = _context({"id": "user-1"})
        context.set_custom_attributes({"plan": "gold", "tier": "enterprise"})
        self._prepare_segmentation(context)

        result = self._holdout_result(
            context, 100, {"or": [{"custom_attribute": {"plan": "gold"}}]}
        )

        self.assertEqual(len(result["matchedHoldouts"]), 1)
        self.assertEqual(
            context.get_post_segmentation_variables(),
            ["plan", "tier"],
        )
        payload = result["holdoutPayloads"][0]
        self.assertEqual(payload["d"]["event"]["props"]["variation"], Constants.VARIATION_IS_PART_OF_HOLDOUT)
        props = payload["d"]["visitor"]["props"]
        self.assertEqual(props["plan"], "gold")
        self.assertEqual(props["tier"], "enterprise")

    def test_not_in_holdout_due_to_traffic_still_sends_custom_attributes(self):
        context = _context({"id": "user-1"})
        context.set_custom_attributes({"plan": "gold", "tier": "enterprise"})
        self._prepare_segmentation(context)

        result = self._holdout_result(
            context, 0, {"or": [{"custom_attribute": {"plan": "gold"}}]}
        )

        self.assertEqual(len(result["matchedHoldouts"]), 0)
        self.assertEqual(len(result["notMatchedHoldouts"]), 1)
        self.assertEqual(
            context.get_post_segmentation_variables(),
            ["plan", "tier"],
        )
        payload = result["holdoutPayloads"][0]
        self.assertEqual(
            payload["d"]["event"]["props"]["variation"],
            Constants.VARIATION_NOT_PART_OF_HOLDOUT,
        )
        props = payload["d"]["visitor"]["props"]
        self.assertEqual(props["plan"], "gold")
        self.assertEqual(props["tier"], "enterprise")

    def test_not_in_holdout_due_to_failed_segment_still_sends_custom_attributes(self):
        context = _context({"id": "user-1"})
        context.set_custom_attributes({"plan": "silver"})
        self._prepare_segmentation(context)

        result = self._holdout_result(
            context, 100, {"or": [{"custom_attribute": {"plan": "gold"}}]}
        )

        self.assertEqual(len(result["matchedHoldouts"]), 0)
        self.assertEqual(len(result["notMatchedHoldouts"]), 1)
        self.assertEqual(context.get_post_segmentation_variables(), ["plan"])
        payload = result["holdoutPayloads"][0]
        self.assertEqual(
            payload["d"]["event"]["props"]["variation"],
            Constants.VARIATION_NOT_PART_OF_HOLDOUT,
        )
        self.assertEqual(payload["d"]["visitor"]["props"]["plan"], "silver")

    def test_custom_attribute_inlist_requires_gateway(self):
        settings = SettingsModel(
            {
                "accountId": 1,
                "sdkKey": "sdk",
                "version": 1,
                "features": [
                    {
                        "id": 4,
                        "key": "featureFlag4",
                        "name": "Feature Flag 4",
                        "type": "FEATURE_FLAG",
                        "status": "ON",
                        "metrics": [{"id": 1, "type": "CUSTOM_GOAL", "identifier": "ghj"}],
                        "rules": [
                            {
                                "type": "FLAG_ROLLOUT",
                                "campaignId": 4,
                                "ruleKey": "rolloutRule1",
                                "variationId": 1,
                            }
                        ],
                        "rulesLinkedCampaign": [
                            {
                                "id": 4,
                                "type": "FLAG_ROLLOUT",
                                "status": "RUNNING",
                                "key": "featureFlag4_rolloutRule1",
                                "name": "Feature Flag 4 : Rollout",
                                "variations": [
                                    {
                                        "id": 1,
                                        "name": "Rollout",
                                        "weight": 100,
                                        "segments": {
                                            "or": [
                                                {
                                                    "custom_attribute": {
                                                        "plan": "inlist(list-1)"
                                                    }
                                                }
                                            ]
                                        },
                                    }
                                ],
                            }
                        ],
                    }
                ],
                "campaigns": [],
                "holdouts": [
                    {
                        "id": 9,
                        "name": "holdout-1",
                        "isGlobal": True,
                        "percentTraffic": 100,
                        "segments": {
                            "or": [
                                {"custom_attribute": {"region": "inlist(list-2)"}}
                            ]
                        },
                    }
                ],
            }
        )
        add_is_gateway_service_required_flag(settings)
        self.assertTrue(settings.get_features()[0].get_is_gateway_service_required())
        self.assertTrue(settings.get_holdouts()[0].get_is_gateway_service_required())

    def _setup_event_singletons(self, account_id="1", sdk_key="sdk"):
        SettingsManager._instance = None
        LogManager({"level": "ERROR"})
        NetworkManager.get_instance({})
        SettingsManager({"sdk_key": sdk_key, "account_id": account_id})
        SegmentationManager._instance = None
        SegmentationManager.get_instance().attach_evaluator()

    def _feature(self):
        return FeatureModel(
            4,
            [],
            "ON",
            "featureFlag4",
            [],
            ImpactCampaignModel({}),
            "FEATURE_FLAG",
            "Feature Flag 4",
        )

    def _evaluate_forced_payload(self, campaign, user_id, custom_attributes):
        self._setup_event_singletons()
        context = ContextModel(
            {"id": user_id, "custom_attributes": custom_attributes}
        )
        SegmentationManager.get_instance().evaluator.context = context
        with patch("wingify.utils.debugger_service_util.send_debug_event_to_vwo"):
            _, _, _, payload = evaluate_rule(
                SettingsModel(_base_settings()),
                self._feature(),
                campaign,
                context,
                {},
                {},
                StorageService(),
                {},
            )
        return context, payload

    def test_forced_rollout_user_adds_custom_attributes_to_variation_shown(self):
        user_id = "forced_on_user"
        hashed = get_uuid(user_id, "1")
        variation = VariationModel(
            1,
            {"or": [{"custom_variable": {"price": "999"}}]},
            0,
            "Rollout",
            [],
            0,
            0,
            "k",
            "rule",
            CampaignTypeEnum.ROLLOUT.value,
            whitelisted_segments={"or": [{"user": hashed}]},
        )
        campaign = CampaignModel(
            4,
            True,
            {},
            [variation],
            "RUNNING",
            CampaignTypeEnum.ROLLOUT.value,
            "featureFlag4_rolloutRule1",
            False,
            "Feature Flag 4 : Rollout",
            percentTraffic=0,
            rule_key="rolloutRule1",
        )

        context, payload = self._evaluate_forced_payload(
            campaign, user_id, {"plan": "gold", "tier": "enterprise"}
        )

        self.assertIsNotNone(payload)
        self.assertEqual(
            context.get_post_segmentation_variables(),
            ["plan", "tier"],
        )
        props = payload["d"]["visitor"]["props"]
        self.assertEqual(props["plan"], "gold")
        self.assertEqual(props["tier"], "enterprise")

    def test_forced_experiment_user_adds_custom_attributes_to_variation_shown(self):
        default = VariationModel(
            1,
            {"or": [{"user": "qa-forced-1"}]},
            50,
            "Default",
            [],
            1,
            5000,
            "default",
            "testingRule1",
            CampaignTypeEnum.AB.value,
        )
        other = VariationModel(
            2,
            {},
            50,
            "Variation-1",
            [],
            5001,
            10000,
            "var1",
            "testingRule1",
            CampaignTypeEnum.AB.value,
        )
        campaign = CampaignModel(
            4,
            True,
            {"or": [{"custom_attribute": {"textplanb": "premium"}}]},
            [default, other],
            "RUNNING",
            CampaignTypeEnum.AB.value,
            "featureFlag4_testingRule1",
            False,
            "Feature Flag 4 : Testing",
            percentTraffic=100,
            rule_key="testingRule1",
        )

        context, payload = self._evaluate_forced_payload(
            campaign, "qa-forced-1", {"textplanb": "premium"}
        )

        self.assertIsNotNone(payload)
        self.assertIn("textplanb", context.get_post_segmentation_variables())
        self.assertEqual(payload["d"]["visitor"]["props"]["textplanb"], "premium")
        self.assertEqual(payload["d"]["event"]["props"]["variation"], "1")

    def _impact_settings(self):
        return {
            "version": 1,
            "sdkKey": "sdk",
            "accountId": 1,
            "features": [
                {
                    "status": "ON",
                    "name": "Impact Feature",
                    "id": 1,
                    "key": "qa-impact",
                    "type": "FEATURE_FLAG",
                    "impactCampaign": {"campaignId": 5, "type": "FLAG_IMPACT"},
                    "rules": [
                        {
                            "ruleKey": "rolloutRule1",
                            "type": "FLAG_ROLLOUT",
                            "variationId": 1,
                            "campaignId": 3,
                        }
                    ],
                    "metrics": [
                        {
                            "identifier": "custom1",
                            "id": 1,
                            "type": "REVENUE_TRACKING",
                        }
                    ],
                }
            ],
            "campaigns": [
                {
                    "status": "RUNNING",
                    "id": 3,
                    "key": "qa-impact_rolloutRule1",
                    "name": "qa-impact_rolloutRule1",
                    "type": "FLAG_ROLLOUT",
                    "isForcedVariationEnabled": False,
                    "segments": {},
                    "variations": [
                        {
                            "id": 1,
                            "name": "Rollout",
                            "weight": 100,
                            "segments": {
                                "or": [
                                    {
                                        "custom_attribute": {
                                            "textplanb": "premium"
                                        }
                                    }
                                ]
                            },
                            "variables": [],
                        }
                    ],
                }
            ],
        }

    def _get_flag_payloads(self, settings, context):
        captured = []

        def capture_batch(batch_payload, account_id, sdk_key):
            if batch_payload:
                captured.extend(batch_payload)

        mock_response = MagicMock(
            status_code=200,
            headers={"Content-Type": "application/json"},
            json=lambda: {},
        )
        patches = [
            patch(
                "wingify.wingify_builder.WingifyBuilder.get_settings",
                return_value=copy.deepcopy(settings),
            ),
            patch(
                "wingify.wingify_builder.WingifyBuilder.update_poll_interval_and_check_and_poll",
                return_value=None,
            ),
            patch("requests.Session.post", return_value=mock_response),
            patch(
                "wingify.packages.network_layer.manager.network_manager.NetworkManager.post",
                return_value=None,
            ),
            patch(
                "wingify.api.get_flag_api.send_impression_for_variation_shown_batch",
                side_effect=capture_batch,
            ),
            patch("wingify.api.get_flag_api.send_impression_for_variation_shown"),
        ]
        for item in patches:
            item.start()
        try:
            client = init({"sdk_key": "sdk", "account_id": "1"})
            flag = client.get_flag("qa-impact", context)
            return flag, captured
        finally:
            for item in patches:
                item.stop()

    def _payload_for_campaign(self, payloads, campaign_id):
        for payload in payloads:
            event_props = payload.get("d", {}).get("event", {}).get("props", {})
            if event_props.get("id") == campaign_id:
                return payload
        return None

    def test_impact_analysis_failed_targeting_includes_custom_attributes(self):
        flag, payloads = self._get_flag_payloads(
            self._impact_settings(),
            {
                "id": "qa-impact-off",
                "custom_attributes": {"textplanb": "basic"},
            },
        )

        self.assertFalse(flag.is_enabled())
        impact = self._payload_for_campaign(payloads, 5)
        self.assertIsNotNone(impact)
        self.assertEqual(impact["d"]["event"]["props"]["variation"], "1")
        self.assertEqual(impact["d"]["visitor"]["props"]["textplanb"], "basic")

    def test_impact_analysis_enabled_user_includes_custom_attributes(self):
        flag, payloads = self._get_flag_payloads(
            self._impact_settings(),
            {
                "id": "qa-impact-on",
                "custom_attributes": {"textplanb": "premium"},
            },
        )

        self.assertTrue(flag.is_enabled())
        impact = self._payload_for_campaign(payloads, 5)
        self.assertIsNotNone(impact)
        self.assertEqual(impact["d"]["event"]["props"]["variation"], "2")
        self.assertEqual(impact["d"]["visitor"]["props"]["textplanb"], "premium")
