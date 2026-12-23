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


from .context_vwo_model import ContextVWOModel
from typing import Any, Dict, List, Optional
from ...utils.data_type_util import is_object
from ...utils.uuid_util import get_uuid
from ...services.settings_manager import SettingsManager
from ...utils.function_util import get_current_unix_timestamp

class ContextModel:
    def __init__(self, context: Dict):
        self.id = context.get("id")
        self.user_agent = context.get("user_agent", None)
        self.ip_address = context.get("ip_address", None)
        self.custom_variables = context.get("custom_variables", {})
        self.custom_attributes = context.get("custom_attributes", {})
        self.variation_targeting_variables = context.get(
            "variation_targeting_variables", {}
        )
        # Accept legacy _vwo or _wingify context keys for UA / device hints
        vwo_context_data = context.get("_vwo") or context.get("_wingify")
        self._vwo = ContextVWOModel(vwo_context_data) if vwo_context_data else None
        self.post_segmentation_variables = context.get("post_segmentation_variables", [])
        self.bucketingSeed = context.get("bucketingSeed")
        self.platform_variables: Optional[Dict[str, Any]] = (
            dict(context.get("platform_variables"))
            if is_object(context.get("platform_variables"))
            else None
        )
        self.session_id = context.get("session_id", None)
        if self.session_id is None:
            self.session_id = get_current_unix_timestamp()
        
        # if uuid is provided in the context, use it, otherwise generate a new one
        if context.get("uuid") is not None:
            self._vwo_uuid = context.get("uuid")
        else:
            self._vwo_uuid = get_uuid(self.id, str(SettingsManager.get_instance().get_account_id()))

    def get_id(self) -> str:
        return str(self.id) if self.id is not None else None

    def set_id(self, id: str) -> None:
        self.id = id
        self._vwo_uuid = get_uuid(self.id, str(SettingsManager.get_instance().get_account_id()))

    def get_user_agent(self) -> str:
        return self.user_agent

    def get_ip_address(self) -> str:
        return self.ip_address

    def get_custom_variables(self) -> Dict:
        return self.custom_variables

    def set_custom_variables(self, custom_variables: Dict) -> None:
        self.custom_variables = custom_variables

    def get_custom_attributes(self) -> Dict:
        return self.custom_attributes

    def set_custom_attributes(self, custom_attributes: Dict) -> None:
        self.custom_attributes = custom_attributes

    def get_variation_targeting_variables(self) -> Dict:
        return self.variation_targeting_variables

    def set_variation_targeting_variables(
        self, variation_targeting_variables: Dict
    ) -> None:
        self.variation_targeting_variables = variation_targeting_variables

    def get_vwo(self) -> ContextVWOModel:
        return self._vwo

    def set_vwo(self, vwo: ContextVWOModel) -> None:
        self._vwo = vwo

    def get_post_segmentation_variables(self) -> List[str]:
        return self.post_segmentation_variables

    def set_post_segmentation_variables(self, post_segmentation_variables: List[str]) -> None:
        self.post_segmentation_variables = post_segmentation_variables
    

    def get_vwo_uuid(self) -> str:
        return self._vwo_uuid

    def set_vwo_uuid(self, vwo_uuid: str) -> None:
        self._vwo_uuid = vwo_uuid
    
    def get_session_id(self) -> int:
        return self.session_id

    def set_session_id(self, session_id: int) -> None:
        self.session_id = session_id
    
    def get_bucketing_seed(self) -> str:
        return self.bucketingSeed
    
    def get_platform_variables(self) -> Optional[Dict[str, Any]]:
        return self.platform_variables

    def set_platform_variables(self, platform_variables: Optional[Dict[str, Any]]) -> None:
        self.platform_variables = (
            dict(platform_variables) if is_object(platform_variables) else None
        )


def attach_custom_attributes_for_post_segmentation(context: "ContextModel") -> None:
    """
    Add every custom attribute key to the context's post-segmentation variables.
    :param context: ContextModel containing the user context
    :return: None
    """
    custom_attributes = context.get_custom_attributes() or {}
    if not custom_attributes:
        return
    existing = list(context.get_post_segmentation_variables() or [])
    for key in custom_attributes:
        if key not in existing:
            existing.append(key)
    context.set_post_segmentation_variables(existing)
