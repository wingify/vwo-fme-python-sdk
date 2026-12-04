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

"""Unit tests for Force Users helpers in ``decision_util``."""

import unittest
from unittest.mock import MagicMock, patch

from wingify.enums.campaign_type_enum import CampaignTypeEnum
from wingify.models.campaign.campaign_model import CampaignModel
from wingify.models.campaign.variation_model import VariationModel
from wingify.packages.logger.core.log_manager import LogManager
from wingify.packages.network_layer.manager.network_manager import NetworkManager
from wingify.packages.segmentation_evaluator.core.segmentation_manager import (
    SegmentationManager,
)
from wingify.services.settings_manager import SettingsManager
from wingify.utils.decision_util import (
    _check_campaign_whitelisting,
    _collect_rollout_force_off_not_operands,
    _force_campaign_key,
    _force_match_user_id,
    _force_rule_type_label,
    _is_force_whitelisting_eligible,
    _is_rollout_campaign,
    _is_user_on_rollout_force_off_list,
    _evaluate_variation_whitelisted_segments,
    _force_on_segments_only,
    _whitelisting_result_map,
    check_whitelisting_and_pre_seg,
)
from wingify.models.user.context_model import ContextModel
from wingify.models.settings.settings_model import SettingsModel
from wingify.models.campaign.feature_model import FeatureModel
from wingify.models.campaign.impact_campaign_model import ImpactCampaignModel
from wingify.utils.model_utils import _parse_variation


def _make_variation(
    variation_id: int = 1,
    name: str = "Rollout-rule-1",
    whitelisted_segments=None,
    segments=None,
    weight: float = 100,
) -> VariationModel:
    return VariationModel(
        id=variation_id,
        segments=segments if segments is not None else {},
        weight=weight,
        name=name,
        variables=[],
        start_range_variation=1,
        end_range_variation=10000,
        key="variationKey",
        rule_key="ruleKey",
        type=CampaignTypeEnum.ROLLOUT.value,
        whitelisted_segments=whitelisted_segments,
    )


def _make_campaign(
    campaign_type: str,
    *,
    is_forced_variation_enabled: bool = True,
    is_user_list_enabled: bool = False,
    variations=None,
    rule_key: str = "rolloutRule1",
    key: str = "feature1_rolloutRule1",
    name: str = "feature1_rolloutRule1",
    percent_traffic: int = 100,
) -> CampaignModel:
    if variations is None:
        variations = [_make_variation()]
    return CampaignModel(
        id=1,
        isForcedVariationEnabled=is_forced_variation_enabled,
        segments={},
        variations=variations,
        status="RUNNING",
        type=campaign_type,
        key=key,
        isAlwaysCheckSegment=False,
        name=name,
        percentTraffic=percent_traffic,
        is_user_list_enabled=is_user_list_enabled,
        rule_key=rule_key,
    )


class ParseWhitelistedSegmentsTest(unittest.TestCase):
    """Tests that settings parsing stores ``whitelistedSegments`` on variations."""

    def test_parse_variation_includes_whitelisted_segments(self):
        segments = {"or": [{"user": "HASHED_USER"}]}
        variation = _parse_variation(
            {
                "id": 1,
                "name": "Rollout-rule-1",
                "weight": 100,
                "segments": {},
                "variables": [],
                "whitelistedSegments": segments,
            }
        )
        self.assertEqual(variation.get_whitelisted_segments(), segments)

    def test_parse_variation_defaults_whitelisted_segments_to_none(self):
        variation = _parse_variation(
            {
                "id": 1,
                "name": "Rollout-rule-1",
                "weight": 100,
                "segments": {},
                "variables": [],
            }
        )
        self.assertIsNone(variation.get_whitelisted_segments())


class ForceUserHelperTest(unittest.TestCase):
    """Tests for pure Force Users helper functions."""

    def test_is_force_whitelisting_eligible_for_supported_types(self):
        for campaign_type in (
            CampaignTypeEnum.AB.value,
            CampaignTypeEnum.ROLLOUT.value,
            CampaignTypeEnum.PERSONALIZE.value,
        ):
            campaign = _make_campaign(campaign_type)
            self.assertTrue(_is_force_whitelisting_eligible(campaign))

    def test_force_match_user_id_for_ab_uses_raw_id_when_user_list_disabled(self):
        campaign = _make_campaign(
            CampaignTypeEnum.AB.value, is_user_list_enabled=False
        )
        self.assertEqual(
            _force_match_user_id(campaign, "raw-user", "HASHED"), "raw-user"
        )

    def test_force_match_user_id_for_ab_uses_hashed_id_when_user_list_enabled(self):
        campaign = _make_campaign(
            CampaignTypeEnum.AB.value, is_user_list_enabled=True
        )
        self.assertEqual(
            _force_match_user_id(campaign, "raw-user", "HASHED"), "HASHED"
        )

    def test_force_match_user_id_for_rollout_and_personalize_always_uses_hashed_id(self):
        for campaign_type in (
            CampaignTypeEnum.ROLLOUT.value,
            CampaignTypeEnum.PERSONALIZE.value,
        ):
            campaign = _make_campaign(campaign_type, is_user_list_enabled=False)
            self.assertEqual(
                _force_match_user_id(campaign, "raw-user", "HASHED"), "HASHED"
            )

    def test_is_rollout_campaign(self):
        self.assertTrue(
            _is_rollout_campaign(_make_campaign(CampaignTypeEnum.ROLLOUT.value))
        )
        self.assertFalse(
            _is_rollout_campaign(_make_campaign(CampaignTypeEnum.AB.value))
        )
        self.assertFalse(
            _is_rollout_campaign(_make_campaign(CampaignTypeEnum.PERSONALIZE.value))
        )

    def test_force_rule_type_label(self):
        self.assertEqual(
            _force_rule_type_label(_make_campaign(CampaignTypeEnum.ROLLOUT.value)),
            "rollout",
        )
        self.assertEqual(
            _force_rule_type_label(_make_campaign(CampaignTypeEnum.PERSONALIZE.value)),
            "personalize",
        )
        self.assertEqual(
            _force_rule_type_label(_make_campaign(CampaignTypeEnum.AB.value)),
            "experiment",
        )

    def test_force_campaign_key(self):
        ab = _make_campaign(
            CampaignTypeEnum.AB.value, rule_key="testingRule1", name="ignored"
        )
        self.assertEqual(_force_campaign_key(ab), "testingRule1")

        rollout = _make_campaign(
            CampaignTypeEnum.ROLLOUT.value,
            rule_key="rolloutRule1",
            name="feature1_rolloutRule1",
        )
        self.assertEqual(
            _force_campaign_key(rollout), "feature1_rolloutRule1_rolloutRule1"
        )

    def test_whitelisting_result_map(self):
        variation = _make_variation(variation_id=7, name="Forced")
        result = _whitelisting_result_map(variation)
        self.assertIs(result["variation"], variation)
        self.assertEqual(result["variationName"], "Forced")
        self.assertEqual(result["variationId"], 7)

    def test_collect_rollout_force_off_not_operands(self):
        dsl = {
            "or": [
                {"user": "FORCE_ON"},
                {"not": {"or": [{"user": "FORCE_OFF_1"}]}},
                {
                    "and": [
                        {"not": {"or": [{"user": "FORCE_OFF_2"}]}},
                    ]
                },
            ]
        }
        results = []
        _collect_rollout_force_off_not_operands(dsl, results)
        self.assertEqual(
            results,
            [
                {"or": [{"user": "FORCE_OFF_1"}]},
                {"or": [{"user": "FORCE_OFF_2"}]},
            ],
        )


class ForceOffListTest(unittest.TestCase):
    """Tests for Rollout Force Off list evaluation."""

    def setUp(self):
        SegmentationManager._instance = None
        SettingsManager._instance = None
        LogManager({"level": "ERROR"})
        NetworkManager.get_instance({})
        SettingsManager(
            {"sdk_key": "test-sdk-key", "account_id": "12345"}
        )
        SegmentationManager.get_instance().attach_evaluator()

    def test_returns_false_when_no_whitelisted_segments(self):
        campaign = _make_campaign(
            CampaignTypeEnum.ROLLOUT.value,
            variations=[_make_variation(whitelisted_segments=None)],
        )
        context = ContextModel({"id": "forced_off_user"})
        self.assertFalse(_is_user_on_rollout_force_off_list(campaign, context))

    def test_returns_true_when_user_matches_not_operand(self):
        force_off_uuid = "9E97C38391AB50BEBB16207A21A79621"
        campaign = _make_campaign(
            CampaignTypeEnum.ROLLOUT.value,
            variations=[
                _make_variation(
                    whitelisted_segments={
                        "or": [
                            {"user": "FORCE_ON"},
                            {"not": {"or": [{"user": force_off_uuid}]}},
                        ]
                    }
                )
            ],
        )
        context = ContextModel({"id": "forced_off_user"})
        context.set_variation_targeting_variables({"_vwoUserId": force_off_uuid})
        self.assertTrue(_is_user_on_rollout_force_off_list(campaign, context))

    def test_returns_false_when_user_does_not_match_not_operand(self):
        force_off_uuid = "9E97C38391AB50BEBB16207A21A79621"
        campaign = _make_campaign(
            CampaignTypeEnum.ROLLOUT.value,
            variations=[
                _make_variation(
                    whitelisted_segments={
                        "or": [
                            {"not": {"or": [{"user": force_off_uuid}]}},
                        ]
                    }
                )
            ],
        )
        context = ContextModel({"id": "normal_user"})
        context.set_variation_targeting_variables(
            {"_vwoUserId": "C6A3A9E4AD025368B159C86DEED9B7E5"}
        )
        self.assertFalse(_is_user_on_rollout_force_off_list(campaign, context))


class EvaluateVariationWhitelistedSegmentsTest(unittest.TestCase):
    """Tests for Force On via variation ``whitelistedSegments``."""

    def setUp(self):
        SegmentationManager._instance = None
        SettingsManager._instance = None
        LogManager({"level": "ERROR"})
        NetworkManager.get_instance({})
        SettingsManager(
            {"sdk_key": "test-sdk-key", "account_id": "12345"}
        )
        SegmentationManager.get_instance().attach_evaluator()

    def test_returns_none_when_whitelisted_segments_missing(self):
        campaign = _make_campaign(
            CampaignTypeEnum.ROLLOUT.value,
            variations=[_make_variation(whitelisted_segments=None)],
        )
        context = ContextModel({"id": "forced_on_user"})
        self.assertIsNone(
            _evaluate_variation_whitelisted_segments(campaign, context)
        )

    @patch("wingify.utils.decision_util.LogManager.get_instance")
    def test_logs_whitelisting_skip_when_whitelisted_segments_missing(
        self, mock_get_instance
    ):
        mock_logger = MagicMock()
        mock_get_instance.return_value = mock_logger
        campaign = _make_campaign(
            CampaignTypeEnum.ROLLOUT.value,
            variations=[_make_variation(whitelisted_segments={})],
        )
        context = ContextModel({"id": "forced_on_user"})

        self.assertIsNone(
            _evaluate_variation_whitelisted_segments(campaign, context)
        )
        mock_logger.info.assert_called()
        logged_message = mock_logger.info.call_args[0][0]
        self.assertIn("skipping evaluating whitelisting", logged_message)
        self.assertIn("forced_on_user", logged_message)

    def test_returns_variation_when_force_on_user_matches(self):
        force_on_uuid = "1BCF52487E905D95B22216DE533F0F9A"
        variation = _make_variation(
            whitelisted_segments={"or": [{"user": force_on_uuid}]}
        )
        campaign = _make_campaign(
            CampaignTypeEnum.ROLLOUT.value, variations=[variation]
        )
        context = ContextModel({"id": "forced_on_user"})
        context.set_variation_targeting_variables({"_vwoUserId": force_on_uuid})

        result = _evaluate_variation_whitelisted_segments(campaign, context)
        self.assertIsNotNone(result)
        self.assertIs(result["variation"], variation)
        self.assertEqual(result["variationId"], 1)

    def test_returns_none_when_user_not_on_force_on_list(self):
        force_on_uuid = "1BCF52487E905D95B22216DE533F0F9A"
        campaign = _make_campaign(
            CampaignTypeEnum.ROLLOUT.value,
            variations=[
                _make_variation(
                    whitelisted_segments={"or": [{"user": force_on_uuid}]}
                )
            ],
        )
        context = ContextModel({"id": "normal_user"})
        context.set_variation_targeting_variables(
            {"_vwoUserId": "C6A3A9E4AD025368B159C86DEED9B7E5"}
        )
        self.assertIsNone(
            _evaluate_variation_whitelisted_segments(campaign, context)
        )

    def test_returns_none_when_only_force_off_not_remains(self):
        force_off_uuid = "9E97C38391AB50BEBB16207A21A79621"
        campaign = _make_campaign(
            CampaignTypeEnum.ROLLOUT.value,
            variations=[
                _make_variation(
                    whitelisted_segments={
                        "and": [{"not": {"or": [{"user": force_off_uuid}]}}]
                    }
                )
            ],
        )
        context = ContextModel({"id": "normal_user"})
        context.set_variation_targeting_variables(
            {"_vwoUserId": "C6A3A9E4AD025368B159C86DEED9B7E5"}
        )
        self.assertIsNone(
            _evaluate_variation_whitelisted_segments(campaign, context)
        )

    def test_force_on_still_matches_when_not_is_present(self):
        force_on_uuid = "1BCF52487E905D95B22216DE533F0F9A"
        force_off_uuid = "9E97C38391AB50BEBB16207A21A79621"
        variation = _make_variation(
            whitelisted_segments={
                "and": [
                    {"not": {"or": [{"user": force_off_uuid}]}},
                    {"or": [{"user": force_on_uuid}]},
                ]
            }
        )
        campaign = _make_campaign(
            CampaignTypeEnum.ROLLOUT.value, variations=[variation]
        )
        context = ContextModel({"id": "forced_on_user"})
        context.set_variation_targeting_variables({"_vwoUserId": force_on_uuid})

        result = _evaluate_variation_whitelisted_segments(campaign, context)
        self.assertIsNotNone(result)
        self.assertEqual(result["variationId"], 1)

    def test_other_user_is_not_forced_on_when_not_is_present(self):
        force_on_uuid = "1BCF52487E905D95B22216DE533F0F9A"
        force_off_uuid = "9E97C38391AB50BEBB16207A21A79621"
        campaign = _make_campaign(
            CampaignTypeEnum.ROLLOUT.value,
            variations=[
                _make_variation(
                    whitelisted_segments={
                        "and": [
                            {"not": {"or": [{"user": force_off_uuid}]}},
                            {"or": [{"user": force_on_uuid}]},
                        ]
                    }
                )
            ],
        )
        context = ContextModel({"id": "normal_user"})
        context.set_variation_targeting_variables(
            {"_vwoUserId": "C6A3A9E4AD025368B159C86DEED9B7E5"}
        )
        self.assertIsNone(
            _evaluate_variation_whitelisted_segments(campaign, context)
        )


class ForceOnSegmentsOnlyTest(unittest.TestCase):
    """Tests that Forced OUT ``not`` nodes are removed before Force On matching."""

    def test_drops_not_and_returns_none_when_nothing_remains(self):
        self.assertIsNone(
            _force_on_segments_only(
                {"not": {"or": [{"user": "FORCE_OFF"}]}}
            )
        )
        self.assertIsNone(
            _force_on_segments_only(
                {"and": [{"not": {"or": [{"user": "FORCE_OFF"}]}}]}
            )
        )

    def test_keeps_force_on_clause_beside_not(self):
        self.assertEqual(
            _force_on_segments_only(
                {
                    "and": [
                        {"not": {"or": [{"user": "FORCE_OFF"}]}},
                        {"or": [{"user": "FORCE_ON"}]},
                    ]
                }
            ),
            {"and": [{"or": [{"user": "FORCE_ON"}]}]},
        )


class CheckCampaignWhitelistingForceUsersTest(unittest.TestCase):
    """Tests that ``_check_campaign_whitelisting`` routes by campaign type."""

    def setUp(self):
        SegmentationManager._instance = None
        SettingsManager._instance = None
        LogManager({"level": "ERROR"})
        NetworkManager.get_instance({})
        SettingsManager(
            {"sdk_key": "test-sdk-key", "account_id": "12345"}
        )
        SegmentationManager.get_instance().attach_evaluator()

    def test_rollout_uses_whitelisted_segments(self):
        force_on_uuid = "1BCF52487E905D95B22216DE533F0F9A"
        variation = _make_variation(
            whitelisted_segments={"or": [{"user": force_on_uuid}]}
        )
        campaign = _make_campaign(
            CampaignTypeEnum.ROLLOUT.value, variations=[variation]
        )
        context = ContextModel({"id": "forced_on_user"})
        context.set_variation_targeting_variables({"_vwoUserId": force_on_uuid})

        result = _check_campaign_whitelisting(campaign, context)
        self.assertIsNotNone(result)
        self.assertEqual(result["variationId"], 1)

    def test_personalize_uses_whitelisted_segments(self):
        force_on_uuid = "A49C5CB405785A7CB1462FC15FBB9215"
        variation = _make_variation(
            variation_id=2,
            name="Personalize-1",
            whitelisted_segments={"or": [{"user": force_on_uuid}]},
        )
        campaign = _make_campaign(
            CampaignTypeEnum.PERSONALIZE.value,
            variations=[variation],
            rule_key="personalizeRule1",
            name="feature1_personalizeRule1",
            key="feature1_personalizeRule1",
        )
        context = ContextModel({"id": "personalize_forced_user"})
        context.set_variation_targeting_variables({"_vwoUserId": force_on_uuid})

        result = _check_campaign_whitelisting(campaign, context)
        self.assertIsNotNone(result)
        self.assertEqual(result["variationId"], 2)


class CheckWhitelistingAndPreSegForceUsersTest(unittest.TestCase):
    """Integration-style tests for Force On / Force Off in ``check_whitelisting_and_pre_seg``."""

    def setUp(self):
        SegmentationManager._instance = None
        SettingsManager._instance = None
        LogManager({"level": "ERROR"})
        NetworkManager.get_instance({})
        SettingsManager(
            {"sdk_key": "test-sdk-key", "account_id": "12345"}
        )
        SegmentationManager.get_instance().attach_evaluator()
        self.settings = SettingsModel(
            {
                "features": [],
                "campaigns": [],
                "version": 1,
                "accountId": 12345,
                "sdkKey": "test-sdk-key",
            }
        )
        self.feature = FeatureModel(
            id=1,
            key="feature1",
            name="Feature1",
            type="FEATURE_FLAG",
            status="ON",
            metrics=[],
            rules=[],
            impactCampaign=ImpactCampaignModel({}),
        )
        self.storage_service = MagicMock()

    def test_rollout_force_off_returns_false(self):
        force_off_uuid = "9E97C38391AB50BEBB16207A21A79621"
        campaign = _make_campaign(
            CampaignTypeEnum.ROLLOUT.value,
            variations=[
                _make_variation(
                    whitelisted_segments={
                        "or": [
                            {"not": {"or": [{"user": force_off_uuid}]}},
                        ]
                    }
                )
            ],
        )
        context = ContextModel({"id": "forced_off_user"})
        decision = {}

        passed, whitelisted = check_whitelisting_and_pre_seg(
            self.settings,
            self.feature,
            campaign,
            context,
            {},
            {},
            self.storage_service,
            decision,
        )
        self.assertFalse(passed)
        self.assertIsNone(whitelisted)

    def test_rollout_force_on_returns_whitelisted_variation(self):
        force_on_uuid = "1BCF52487E905D95B22216DE533F0F9A"
        variation = _make_variation(
            whitelisted_segments={"or": [{"user": force_on_uuid}]}
        )
        campaign = _make_campaign(
            CampaignTypeEnum.ROLLOUT.value, variations=[variation]
        )
        context = ContextModel({"id": "forced_on_user"})
        decision = {}

        passed, whitelisted = check_whitelisting_and_pre_seg(
            self.settings,
            self.feature,
            campaign,
            context,
            {},
            {},
            self.storage_service,
            decision,
        )
        self.assertTrue(passed)
        self.assertIsNotNone(whitelisted)
        self.assertEqual(whitelisted["variationId"], 1)
        self.assertEqual(
            context.get_variation_targeting_variables().get("_vwoUserId"),
            force_on_uuid,
        )

    @patch(
        "wingify.utils.decision_util.CampaignDecisionService.get_pre_segmentation_decision",
        return_value=False,
    )
    def test_custom_variables_use_is_user_list_enabled_not_force_match(
        self, _mock_pre_seg
    ):
        """Rollout force-match hashes targeting id; custom vars still follow isUserListEnabled."""
        campaign = _make_campaign(
            CampaignTypeEnum.ROLLOUT.value,
            is_user_list_enabled=False,
            variations=[
                _make_variation(
                    whitelisted_segments={
                        "or": [{"user": "1BCF52487E905D95B22216DE533F0F9A"}]
                    }
                )
            ],
        )
        context = ContextModel({"id": "normal_user"})
        decision = {}

        check_whitelisting_and_pre_seg(
            self.settings,
            self.feature,
            campaign,
            context,
            {},
            {},
            self.storage_service,
            decision,
        )

        self.assertEqual(
            context.get_custom_variables().get("_vwoUserId"),
            "normal_user",
        )
        self.assertNotEqual(
            context.get_variation_targeting_variables().get("_vwoUserId"),
            "normal_user",
        )

    def test_personalize_force_on_returns_whitelisted_variation(self):
        force_on_uuid = "A49C5CB405785A7CB1462FC15FBB9215"
        variation = _make_variation(
            variation_id=3,
            name="Personalize-forced",
            whitelisted_segments={"or": [{"user": force_on_uuid}]},
        )
        campaign = _make_campaign(
            CampaignTypeEnum.PERSONALIZE.value,
            variations=[variation],
            rule_key="personalizeRule1",
            name="feature1_personalizeRule1",
            key="feature1_personalizeRule1",
        )
        context = ContextModel({"id": "personalize_forced_user"})
        decision = {}

        passed, whitelisted = check_whitelisting_and_pre_seg(
            self.settings,
            self.feature,
            campaign,
            context,
            {},
            {},
            self.storage_service,
            decision,
        )
        self.assertTrue(passed)
        self.assertIsNotNone(whitelisted)
        self.assertEqual(whitelisted["variationId"], 3)

    @patch(
        "wingify.utils.decision_util.CampaignDecisionService.get_pre_segmentation_decision",
        return_value=False,
    )
    def test_rollout_falls_through_to_pre_seg_when_not_forced(self, _mock_pre_seg):
        campaign = _make_campaign(
            CampaignTypeEnum.ROLLOUT.value,
            is_forced_variation_enabled=True,
            variations=[
                _make_variation(
                    whitelisted_segments={
                        "or": [{"user": "1BCF52487E905D95B22216DE533F0F9A"}]
                    }
                )
            ],
        )
        context = ContextModel({"id": "normal_user"})
        decision = {}

        passed, whitelisted = check_whitelisting_and_pre_seg(
            self.settings,
            self.feature,
            campaign,
            context,
            {},
            {},
            self.storage_service,
            decision,
        )
        self.assertFalse(passed)
        self.assertIsNone(whitelisted)
        _mock_pre_seg.assert_called_once()

    @patch(
        "wingify.utils.decision_util.CampaignDecisionService.get_pre_segmentation_decision",
        return_value=False,
    )
    def test_force_off_only_does_not_force_other_users(self, mock_pre_seg):
        force_off_uuid = "9E97C38391AB50BEBB16207A21A79621"
        campaign = _make_campaign(
            CampaignTypeEnum.ROLLOUT.value,
            variations=[
                _make_variation(
                    whitelisted_segments={
                        "and": [{"not": {"or": [{"user": force_off_uuid}]}}]
                    }
                )
            ],
        )
        context = ContextModel({"id": "normal_user"})
        decision = {}

        passed, whitelisted = check_whitelisting_and_pre_seg(
            self.settings,
            self.feature,
            campaign,
            context,
            {},
            {},
            self.storage_service,
            decision,
        )
        self.assertFalse(passed)
        self.assertIsNone(whitelisted)
        mock_pre_seg.assert_called_once()

    @patch(
        "wingify.utils.decision_util.CampaignDecisionService.get_pre_segmentation_decision",
        return_value=False,
    )
    def test_personalize_not_only_does_not_force_other_users(self, mock_pre_seg):
        force_off_uuid = "9E97C38391AB50BEBB16207A21A79621"
        campaign = _make_campaign(
            CampaignTypeEnum.PERSONALIZE.value,
            variations=[
                _make_variation(
                    whitelisted_segments={
                        "not": {"or": [{"user": force_off_uuid}]}
                    }
                )
            ],
            rule_key="personalizeRule1",
            name="feature1_personalizeRule1",
        )
        context = ContextModel({"id": "normal_user"})
        decision = {}

        passed, whitelisted = check_whitelisting_and_pre_seg(
            self.settings,
            self.feature,
            campaign,
            context,
            {},
            {},
            self.storage_service,
            decision,
        )
        self.assertFalse(passed)
        self.assertIsNone(whitelisted)
        mock_pre_seg.assert_called_once()


if __name__ == "__main__":
    unittest.main()
