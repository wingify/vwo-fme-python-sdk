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

"""Unit tests for integrations callback shaping in ``get_flag_api``."""

import unittest
from unittest.mock import MagicMock

from wingify.api.get_flag_api import _sanitize_decision_for_integrations


class GetFlagApiSanitizeTest(unittest.TestCase):
    """Tests for ``_sanitize_decision_for_integrations``."""

    def _context(self, user_id="plain-user"):
        context = MagicMock()
        context.get_id.return_value = user_id
        context.get_vwo_uuid.return_value = "HASHEDUUID"
        return context

    def test_sanitize_sets_plain_vwo_user_id_on_targeting_variables(self):
        """Force-list matching may hash ``_vwoUserId``; the callback gets the plain id."""
        decision = {
            "userId": "plain-user",
            "uuidID": "HASHEDUUID",
            "variation_targeting_variables": {
                "_vwoUserId": "HASHEDUUID",
                "plan": "pro",
            },
        }

        _sanitize_decision_for_integrations(decision, self._context())

        self.assertEqual(decision["userId"], "plain-user")
        self.assertEqual(decision["uuidID"], "HASHEDUUID")
        self.assertEqual(
            decision["variation_targeting_variables"],
            {"_vwoUserId": "plain-user", "plan": "pro"},
        )

    def test_sanitize_creates_targeting_variables_when_missing(self):
        """Holdout callbacks never run whitelisting, so targeting vars may be absent."""
        decision = {"userId": "plain-user", "uuidID": "HASHEDUUID"}

        _sanitize_decision_for_integrations(decision, self._context())

        self.assertEqual(decision["uuidID"], "HASHEDUUID")
        self.assertEqual(
            decision["variation_targeting_variables"],
            {"_vwoUserId": "plain-user"},
        )
