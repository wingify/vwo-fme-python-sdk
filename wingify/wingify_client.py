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


from wingify.services.batch_event_queue import BatchEventQueue
from .models.settings.settings_model import SettingsModel
from .utils.settings_util import set_settings_and_add_campaigns_to_rules
from .services.url_service import UrlService
from .packages.logger.core.log_manager import LogManager
from .utils.log_message_util import info_messages, error_messages, debug_messages
from .services.hooks_manager import HooksManager
from .models.user.context_model import ContextModel
from .models.user.get_flag import GetFlag
from .api.get_flag_api import GetFlagApi
from .api.track_api import TrackApi
from .api.set_attribute_api import SetAttributeApi
from typing import Dict, Any
from .utils.data_type_util import is_string, is_object, is_boolean
from .services.settings_manager import SettingsManager
from .enums.api_enum import ApiEnum
from .utils.aliasing_util import get_alias_user_id
from .utils.aliasing_util import set_alias as set_user_alias_util
from .utils.uuid_util import is_web_uuid, get_uuid
from .utils.function_util import get_current_unix_timestamp
from .enums.sdk_status_code_enum import SdkStatusCodeEnum

class WingifyClient:
    """
    Canonical FME SDK client. All feature evaluation, tracking, and attribute APIs
    are implemented here. Legacy VWO integrations use VWOClient (alias) from vwo_client.py.
    """
    _settings: SettingsModel = None
    original_settings: Dict = None
    batch_event_queue: BatchEventQueue = None
    _client_instance = None

    def __init__(self, settings: str, options: Dict):
        self.options = options
        self.lifecycle_status = SdkStatusCodeEnum.SDK_INITIALIZING
        self.is_settings_valid = False
        try:
            if settings is None or settings == {} or not SettingsManager.is_settings_valid(settings):
                self.lifecycle_status = SdkStatusCodeEnum.SDK_INIT_FAILED
                return
            set_settings_and_add_campaigns_to_rules(settings, self)

            # Singleton — one active client per process
            if WingifyClient._client_instance is None:
                WingifyClient._client_instance = self

            UrlService(self._settings.get_collection_prefix())

            self.is_settings_valid = True
            self.lifecycle_status = SdkStatusCodeEnum.SDK_INITIALIZED
            LogManager.get_instance().info(info_messages.get("CLIENT_INITIALIZED"))
        except Exception as err:
            self.lifecycle_status = SdkStatusCodeEnum.SDK_INIT_FAILED
            self.is_settings_valid = False
            log_manager = LogManager.get_instance()
            if log_manager:
                log_manager.error_log(
                    "EXECUTION_FAILED",
                    data={"apiName": ApiEnum.INIT.value, "err": str(err)},
                    debug_data={"an": ApiEnum.INIT.value},
                )

    @staticmethod
    def get_instance():
        """Return the singleton WingifyClient instance, if initialized."""
        return WingifyClient._client_instance
    
    # Getter for the batch_event_queue
    def get_batch_event_queue(self):
        return self._batch_event_queue  

    # Setter for the batch_event_queue
    def set_batch_event_queue(self, value):
        self._batch_event_queue = value

    def get_status(self) -> str:
        """Return this client's current init lifecycle status name, e.g. ``SDK_INITIALIZED``."""
        log_manager = LogManager.get_instance()
        if log_manager:
            log_manager.debug(
                debug_messages.get("API_CALLED").format(apiName=ApiEnum.GET_STATUS.value)
            )
        return self.lifecycle_status.value

    def _mark_ready_after_settings_update(self) -> None:
        """If init failed, a later successful settings update makes this client ready."""
        if (
            self.lifecycle_status == SdkStatusCodeEnum.SDK_INITIALIZED
            and self.is_settings_valid
        ):
            return

        UrlService(self._settings.get_collection_prefix())
        if WingifyClient._client_instance is None:
            WingifyClient._client_instance = self

        self.is_settings_valid = True
        self.lifecycle_status = SdkStatusCodeEnum.SDK_INITIALIZED
        LogManager.get_instance().info(info_messages.get("CLIENT_INITIALIZED"))

    def stop_batching_after_init_failure(self) -> None:
        """Drop queued events and cancel the batch timer so a failed init does not keep flushing."""
        queue = getattr(self, "batch_event_queue", None)
        if queue:
            queue.discard_queued_events()

    def get_flag(self, feature_key: str, context: Dict) -> GetFlag:
        """
        Retrieves the value of a feature flag for a given feature key and context.
        This method validates the feature key and context, ensures the settings are valid, and then uses the FlagApi to get the flag value.

        :param feature_key: The key of the feature to retrieve.
        :param context: The context in which the feature flag is being retrieved, must include a valid user ID.
        :return: The feature flag value.
        """
        api_name = "getFlag"
        uuid = None
        try:
            LogManager.get_instance().debug(
                debug_messages.get("API_CALLED").format(apiName=api_name)
            )
            self._validate_context(context, api_name)
            # get uuid from context
            uuid = self._get_uuid_from_context(context, api_name)
        except Exception as err:
            LogManager.get_instance().error_log("EXECUTION_FAILED", data={"apiName": api_name, "err": str(err)}, debug_data={"an": ApiEnum.GET_FLAG.value})
            return GetFlag(is_enabled=False, variables=[], session_id=context.get("session_id", get_current_unix_timestamp()), uuid=uuid)

        get_flag_response = GetFlag(is_enabled=False, variables=[], session_id=context.get("session_id", get_current_unix_timestamp()), uuid=uuid)

        try:
            hook_manager = HooksManager(self.options)

            # Validate featureKey is a string
            if not isinstance(feature_key, str):
                LogManager.get_instance().error(
                    error_messages.get("INVALID_PARAM").format(
                        apiName=api_name,
                        key=feature_key,
                        type=type(feature_key).__name__,
                        correctType="string",
                    )
                )
                raise TypeError("TypeError: featureKey should be a string")

            # Validate settings are loaded and valid
            settings_manager = SettingsManager.get_instance()
            if not settings_manager or not settings_manager.is_settings_valid(self.original_settings):
                LogManager.get_instance().error(
                    error_messages.get("INVALID_SETTINGS_SCHEMA")
                )
                raise ValueError("Invalid Settings")

            context_copy = context.copy()
            context_copy["uuid"] = uuid
            if "bucketingSeed" in context:
                bucketing_seed = context.get("bucketingSeed")
                if not isinstance(bucketing_seed, str) or not bucketing_seed.strip():
                    LogManager.get_instance().error(
                        error_messages.get("INVALID_BUCKETING_SEED")
                    )
                    del context_copy["bucketingSeed"]

            context_model = ContextModel(context_copy)

            if self.options.get("is_aliasing_enabled"):
                context_model.set_id(get_alias_user_id(context_model))

            # Fetch the feature flag value using FlagApi
            flag_api = GetFlagApi()
            data = flag_api.get(
                feature_key, self._settings, context_model, hook_manager
            )

            return data

        except (TypeError, ValueError) as err:
            LogManager.get_instance().error_log("EXECUTION_FAILED", data={"apiName": api_name, "err": str(err)}, debug_data={"an": ApiEnum.GET_FLAG.value})
            return get_flag_response

        except Exception as err:
            LogManager.get_instance().error_log("EXECUTION_FAILED", data={"apiName": api_name, "err": str(err)}, debug_data={"an": ApiEnum.GET_FLAG.value})
            return get_flag_response

    def track_event(
        self, event_name: str, context: Dict, event_properties: Dict[str, Any] = {}
    ) -> Dict:
        """
        Tracks an event with specified properties and context.
        This method validates the types of the inputs and ensures the settings and user context are valid before proceeding.

        :param event_name: The name of the event to track.
        :param context: The context in which the event is being
        :param event_properties: The properties of the event.
        """
        api_name = "track_event"

        try:
            hook_manager = HooksManager(self.options)

            LogManager.get_instance().debug(
                debug_messages.get("API_CALLED").format(apiName=api_name)
            )

            # Validate featureKey is a string
            if not is_string(event_name):
                LogManager.get_instance().error(
                    error_messages.get("INVALID_PARAM").format(
                        apiName=api_name,
                        key="event_name",
                        type=type(event_name).__name__,
                        correctType="string",
                    )
                )
                raise TypeError("TypeError: event_name should be a string")

            if not is_object(event_properties):
                LogManager.get_instance().error(
                    error_messages.get("INVALID_PARAM").format(
                        apiName=api_name,
                        key="event_properties",
                        type=type(event_properties).__name__,
                        correctType="object",
                    )
                )
                raise TypeError("TypeError: event_properties should be an object")

            # Validate settings are loaded and valid
            settings_manager = SettingsManager.get_instance()
            if not settings_manager or not settings_manager.is_settings_valid(self.original_settings):
                LogManager.get_instance().error(
                    error_messages.get("INVALID_SETTINGS_SCHEMA")
                )
                raise ValueError("Invalid Settings")

            self._validate_context(context, api_name)

            context_copy = context.copy()
            context_copy["uuid"] = self._get_uuid_from_context(context, api_name)
            context_model = ContextModel(context_copy)

            if self.options.get("is_aliasing_enabled"):
                context_model.set_id(get_alias_user_id(context_model))

            # Fetch the feature flag value using FlagApi
            trackApi = TrackApi()
            data = trackApi.track(
                self._settings,
                event_name,
                context_model,
                event_properties,
                hook_manager,
            )

            return data

        except (TypeError, ValueError) as err:
            LogManager.get_instance().error_log("EXECUTION_FAILED", data={"apiName": api_name, "err": str(err)}, debug_data={"an": ApiEnum.TRACK_EVENT.value})
            return {event_name: False}

        except Exception as err:
            LogManager.get_instance().error_log("EXECUTION_FAILED", data={"apiName": api_name, "err": str(err)}, debug_data={"an": ApiEnum.TRACK_EVENT.value})
            return {event_name: False}

    def set_attribute(
        self, key_or_map: Any, value_or_context: Any, context: Dict = None
    ):
        """
        Sets an attribute for a user in the context provided.
        This method can be called in two ways:
        1. set_attribute(key, value, context) - Sets a single attribute
        2. set_attribute(attribute_map, context) - Sets multiple attributes

        The attribute values must be either strings, integers, or booleans.

        :param key_or_map: Either the attribute key (str) or a map of attributes (Dict)
        :param value_or_context: Either the attribute value or the context (if key_or_map is a Dict)
        :param context: The context in which the attribute is being set (only used when setting single attribute)
        """
        api_name = "set_attribute"

        try:
            LogManager.get_instance().debug(
                debug_messages.get("API_CALLED").format(apiName=api_name)
            )

            # Determine which calling pattern is being used
            if context is not None:
                # Single attribute pattern: (key, value, context)
                if not is_string(key_or_map) or key_or_map == '':
                    LogManager.get_instance().error(
                        error_messages.get("INVALID_PARAM").format(
                            apiName=api_name,
                            key="key",
                            type=type(key_or_map).__name__,
                            correctType="string",
                        )
                    )
                    raise TypeError("TypeError: key should be a string")

                if not isinstance(value_or_context, (str, int, bool, float)) or value_or_context == '':
                    LogManager.get_instance().error(
                        error_messages.get("INVALID_PARAM").format(
                            apiName=api_name,
                            key="value",
                            type=type(value_or_context).__name__,
                            correctType="string, integer, float, or boolean",
                        )
                    )
                    raise TypeError(
                        "TypeError: value should be a string, integer, float, or boolean"
                    )

                attribute_map = {key_or_map: value_or_context}
                user_context = context
            else:
                # Multiple attributes pattern: (attribute_map, context)
                if not is_object(key_or_map) or not key_or_map:
                    LogManager.get_instance().error(
                        error_messages.get("INVALID_PARAM").format(
                            apiName=api_name,
                            key="attribute_map",
                            type=type(key_or_map).__name__,
                            correctType="object",
                        )
                    )
                    raise TypeError(
                        "TypeError: attribute_map should be a non-empty object"
                    )

                # Validate all keys and values in the attribute map
                for key, value in key_or_map.items():
                    if not is_string(key):
                        LogManager.get_instance().error(
                            error_messages.get("INVALID_PARAM").format(
                                apiName=api_name,
                                key="key",
                                type=type(key).__name__,
                                correctType="string",
                            )
                        )
                        raise TypeError("TypeError: key should be a string")
                    if not isinstance(value, (str, int, bool, float)):
                        LogManager.get_instance().error(
                            error_messages.get("INVALID_PARAM").format(
                                apiName=api_name,
                                key=f"value for key '{key}'",
                                type=type(value).__name__,
                                correctType="string, integer, float, or boolean",
                            )
                        )
                        raise TypeError(
                            f"TypeError: value for key '{key}' should be a string, integer, float or boolean"
                        )

                attribute_map = key_or_map
                user_context = value_or_context

            # Validate settings are loaded and valid
            settings_manager = SettingsManager.get_instance()
            if not settings_manager or not settings_manager.is_settings_valid(self.original_settings):
                LogManager.get_instance().error(
                    error_messages.get("INVALID_SETTINGS_SCHEMA")
                )
                raise ValueError("Invalid Settings")

            self._validate_context(user_context, api_name)

            context_copy = user_context.copy()
            context_copy["uuid"] = self._get_uuid_from_context(user_context, api_name)
            context_model = ContextModel(context_copy)

            if self.options.get("is_aliasing_enabled"):
                context_model.set_id(get_alias_user_id(context_model))

            set_attribute_api = SetAttributeApi()
            set_attribute_api.set_attribute(
                self._settings, attribute_map, context_model
            )
            return

        except (TypeError, ValueError) as err:
            LogManager.get_instance().error_log("EXECUTION_FAILED", data={"apiName": api_name, "err": str(err)}, debug_data={"an": ApiEnum.SET_ATTRIBUTE.value})
            return

        except Exception as err:
            LogManager.get_instance().error_log("EXECUTION_FAILED", data={"apiName": api_name, "err": str(err)}, debug_data={"an": ApiEnum.SET_ATTRIBUTE.value})
            return

    def update_settings(self, settings: Dict = None, is_via_webhook=True):
        """
        Updates the settings for the client.
        :param settings: The settings to update.
        :param is_via_webhook: Whether the settings are being updated via webhook.
        """

        api_name = "update_settings"

        try:
            LogManager.get_instance().debug(
                debug_messages.get("API_CALLED").format(apiName=api_name)
            )

            # check if settings are None or empty
            settings_to_update = settings
            if settings_to_update is None or settings_to_update == {}:
                # fetch the latest settings
                settings_to_update = SettingsManager.get_instance().fetch_settings(
                    is_via_webhook,
                    api_name
                )

            # validate the settings
            settings_manager = SettingsManager.get_instance()
            if not settings_manager or not settings_manager.is_settings_valid(settings_to_update):
                LogManager.get_instance().error(
                    error_messages.get("INVALID_SETTINGS_SCHEMA")
                )
                raise ValueError("TypeError: Invalid Settings schema")

            # update the settings
            set_settings_and_add_campaigns_to_rules(settings_to_update, self)
            self._mark_ready_after_settings_update()
            LogManager.get_instance().info(
                info_messages.get("SETTINGS_UPDATED").format(
                    apiName=api_name, isViaWebhook=is_via_webhook
                )
            )
            return

        except Exception as err:
            LogManager.get_instance().error_log("UPDATING_CLIENT_INSTANCE_FAILED_WHEN_WEBHOOK_TRIGGERED", data={"apiName": api_name, "isViaWebhook": is_via_webhook, "err": str(err)}, debug_data={"an": ApiEnum.UPDATE_SETTINGS.value})
            return
    
    
    def flush_events(self):
        """
        Flushes events from the batch event queue and clears the queue.
        This method will also handle calling the flush callback upon completion.
        """
        api_name = "flush_events"
        try:
            # Log that the API has been called
            LogManager.get_instance().debug(
                debug_messages.get("API_CALLED").format(apiName=api_name)
            )
            
            if self.batch_event_queue:
                LogManager.get_instance().debug(
                    f"Flushing events for accountId: {self.options.get('account_id')}. Queue size: {len(self.batch_event_queue.batch_queue)}"
                )
                # Trigger the flush and clear the queue
                flush_result = self.batch_event_queue.flush_and_clear_timer()
                return flush_result
            else:
                LogManager.get_instance().debug(
                    f"Cannot flush events. Batch event queue is empty for accountId: {self.options.get('account_id')}"
                )
                return False

        except Exception as err:
            LogManager.get_instance().error_log("EXECUTION_FAILED", data={"apiName": api_name, "err": str(err)}, debug_data={"an": ApiEnum.FLUSH_EVENTS.value})
            return False
    
    def set_alias(self, user_id_or_context: Any, alias_id: str) -> bool:
        """
        Set an alias for a given user id using the gateway service.

        :param user_id_or_context: User id or context to be aliased
        :param alias_id: Alias id to be set for the user id
        :return: True if the alias was set successfully, else False
        """
        api_name = "setAlias"
        try:
            LogManager.get_instance().debug(
                debug_messages.get("API_CALLED").format(apiName=api_name)
            )

            # check if aliasing is enabled
            if not self.options.get("is_aliasing_enabled"):
                raise ValueError("Aliasing is not enabled")

            # check if gateway service is provided
            settings_manager = SettingsManager.get_instance()
            if not settings_manager or not settings_manager.is_gateway_service_provided:
                raise ValueError("Gateway service is not provided")

            user_id = user_id_or_context if isinstance(user_id_or_context, str) else user_id_or_context.get("id")

            # check if user id is provided
            if not isinstance(user_id, str) or not user_id or not user_id.strip():
                raise TypeError("User ID is required")

            # check if alias id is provided
            if not isinstance(alias_id, str) or not alias_id or not alias_id.strip():
                raise TypeError("Alias ID is required")

            # remove whitespaces from alias id and trim user id
            alias_id_clean = "".join(alias_id.strip().split())
            user_id_clean = user_id.strip()

            # check if user id and alias id are the same
            if user_id_clean == alias_id_clean:
                raise ValueError("User ID and Alias ID cannot be the same")

            # set alias on gateway service
            return set_user_alias_util(user_id_clean, alias_id_clean)
        except Exception as err:
            LogManager.get_instance().error_log("EXECUTION_FAILED", data={"apiName": api_name, "err": str(err)}, debug_data={"an": ApiEnum.SET_ALIAS.value})
            return False
    
    def _validate_context(self, context: Dict, api_name: str) -> None:
        """
        Validates that context contains a string user ID.

        :param context: The context object passed to an API.
        :param api_name: The name of the API calling this method.
        """
        if not context or not is_object(context) or "id" not in context:
            LogManager.get_instance().error(
                error_messages.get("INVALID_CONTEXT_PASSED")
            )
            raise ValueError("Invalid context")

        if not isinstance(context.get("id"), str):
            LogManager.get_instance().error(
                error_messages.get("INVALID_CONTEXT_USER_ID")
            )
            raise ValueError("user_id under context must be a string value")

    def _get_uuid_from_context(self, context: Dict, api_name: str) -> str:
        """
        Gets the UUID from the context.
        :param context: The context to get the UUID from.
        :param api_name: The name of the API calling this method.
        :return: The UUID from the context.
        """
        if self._settings.get_is_web_connectivity_enabled():
            # if web connectivity is enabled, check if context id is a valid web UUID
            if is_web_uuid(context.get("id")):
                # if it is a valid web UUID, return it
                LogManager.get_instance().debug(debug_messages.get("WEB_UUID_FOUND").format(apiName=api_name, uuid=context.get("id")))
                return context.get("id")

            # if use_id_for_web is true and context id is not a valid web UUID, throw error
            if context.get("use_id_for_web") is True:
                raise ValueError("UUID passed in context is not a valid UUID")

            # if use_id_for_web is false, fallback to server‑side UUID derivation
            return get_uuid(context.get("id"), str(SettingsManager.get_instance().get_account_id()))

        # if web connectivity is disabled, fallback to server‑side UUID derivation
        return get_uuid(context.get("id"), str(SettingsManager.get_instance().get_account_id()))