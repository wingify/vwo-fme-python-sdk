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


from typing import Any, Dict
from ..packages.network_layer.manager.network_manager import NetworkManager
from ..services.settings_manager import SettingsManager
from ..packages.logger.core.log_manager import LogManager
from ..packages.network_layer.models.request_model import RequestModel
from ..services.url_service import UrlService
from urllib.parse import urlencode
import json
import re
from ..models.settings.settings_model import SettingsModel
from ..enums.campaign_type_enum import CampaignTypeEnum
from ..enums.api_enum import ApiEnum
from ..models.user.context_model import ContextModel


def get_from_gateway_service(query_params: Dict[str, Any], endpoint: str, context: ContextModel) -> Any:
    """
    Get the data from the gateway service.

    :param query_params: The query parameters to send to the gateway service.
    :param endpoint: The endpoint to send the request to.
    :param context: The context to send to the gateway service.
    :return: The data from the gateway service.
    """
    network_instance = NetworkManager.get_instance()

    is_gateway_service = SettingsManager.get_instance().is_gateway_service_provided

    # Check if the base URL is correctly set
    if not SettingsManager.get_instance().is_gateway_service_provided:
        LogManager.get_instance().error_log("INVALID_GATEWAY_URL", debug_data={"an": ApiEnum.GET_FLAG.value, "uuid": context.get_vwo_uuid(), "sId": context.get_session_id()})
        return False

    try:
        # Create a new request model instance with the provided parameters
        request = RequestModel(
            url=SettingsManager.get_instance().get_settings_hostname(),
            method="GET",
            path=UrlService.get_endpoint_with_collection_prefix(
                endpoint=endpoint, is_gateway_service=is_gateway_service
            ),
            query=query_params,
            scheme=SettingsManager.get_instance().protocol,
            port=SettingsManager.get_instance().port,
        )

        # Perform the network GET request synchronously
        response = network_instance.get(request)

        # Return the data from the response
        return response.get_data() if response else False
    except Exception as e:
        LogManager.get_instance().error_log("ERROR_FETCHING_DATA_FROM_GATEWAY", data={"err": str(e)}, debug_data={"an": ApiEnum.GET_FLAG.value, "uuid": context.get_vwo_uuid(), "sId": context.get_session_id()})
        return False

def post_to_gateway_service(query_params: Dict[str, Any], payload: Dict[str, Any], endpoint: str) -> Any:
    """
    Post the data to the gateway service.

    :param query_params: The query parameters to send to the gateway service.
    :param payload: The payload to send to the gateway service.
    :param endpoint: The endpoint to send the request to.
    :return: The data to the gateway service.
    """
    network_instance = NetworkManager.get_instance()

    is_gateway_service = SettingsManager.get_instance().is_gateway_service_provided

    # Check if the base URL is correctly set
    if not SettingsManager.get_instance().is_gateway_service_provided:
        LogManager.get_instance().error_log("INVALID_GATEWAY_URL", debug_data={"an": ApiEnum.GET_FLAG.value})
        return False

    try:
        # Create a new request model instance with the provided parameters
        request = RequestModel(
            url=SettingsManager.get_instance().get_settings_hostname(),
            method="POST",
            path=UrlService.get_endpoint_with_collection_prefix(endpoint=endpoint, is_gateway_service=is_gateway_service),
            query=query_params,
            body=payload,
            scheme=SettingsManager.get_instance().protocol,
            port=SettingsManager.get_instance().port,
        )

        # Perform the network GET request synchronously
        response = network_instance.post(request)

        # Return the data from the response
        return response.get_data() if response else False
    except Exception as e:
        LogManager.get_instance().error_log("ERROR_SENDING_DATA_TO_GATEWAY", data={"err": str(e)}, debug_data={"an": ApiEnum.GET_FLAG.value})
        return False

def get_query_params(query_params: Dict[str, Any]) -> Dict[str, str]:
    """
    Get the query parameters for the gateway service.

    :param query_params: The query parameters to send to the gateway service.
    :return: The query parameters for the gateway service.
    """
    encoded_params = {
        key: urlencode({key: str(value)})[len(key) + 1 :]
        for key, value in query_params.items()
    }
    return encoded_params


def add_is_gateway_service_required_flag(settings: SettingsModel) -> None:
    """
    Add the is gateway service required flag to the settings.

    :param settings: The settings to add the is gateway service required flag to.
    """
    # Regex pattern to match the specified fields
    main_pattern = re.compile(
        r"\b(country|region|city|os|device_type|browser_string|ua|os_version|browser_version)\b", re.IGNORECASE
    )
    # Regex pattern to match inlist(...) under custom_variable
    custom_variable_pattern = re.compile(r"inlist\([^)]*\)", re.IGNORECASE)

    for feature in settings.get_features():
        rules = feature.get_rules_linked_campaign()
        for rule in rules:
            segments = {}
            if rule.get_type() in [
                CampaignTypeEnum.PERSONALIZE.value,
                CampaignTypeEnum.ROLLOUT.value,
            ]:
                segments = rule.get_variations()[0].get_segments()
            else:
                segments = rule.get_segments()

            if segments:
                json_segments = json.dumps(segments)

                # Check if the json_segments contain the specified fields
                matches = main_pattern.findall(json_segments)

                # Check if json_segments contain "custom_variable" or "custom_attribute"
                if (
                    '"custom_variable"' in json_segments
                    or '"custom_attribute"' in json_segments
                ):
                    custom_matches = custom_variable_pattern.findall(json_segments)
                else:
                    custom_matches = []

                # If there are matches in either the main or custom variable patterns, set the flag
                if matches or custom_matches:
                    feature.set_is_gateway_service_required(True)
                    break

    for holdout in settings.get_holdouts():
        segments = holdout.get_segments()
        if segments:
            json_segments = json.dumps(segments)
            matches = main_pattern.findall(json_segments)

            if (
                '"custom_variable"' in json_segments
                or '"custom_attribute"' in json_segments
            ):
                custom_matches = custom_variable_pattern.findall(json_segments)
            else:
                custom_matches = []

            if matches or custom_matches:
                holdout.set_is_gateway_service_required(True)
                break