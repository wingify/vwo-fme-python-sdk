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


class Constants:
    # TODO: read from setup.py
    sdk_meta = {
        "name": "vwo-fme-python-sdk",
        "version": "1.70.0",
    }

    SDK_VERSION = sdk_meta["version"]

    # Brand-specific values (runtime selection via is_via_vwo.
    VWO_SDK_NAME = "vwo-fme-python-sdk"
    WINGIFY_SDK_NAME = "wingify-fme-python-sdk"

    VWO_HOST_NAME = "dev.visualwebsiteoptimizer.com"
    WINGIFY_SETTINGS_HOST_NAME = "edge.wingify.net"
    WINGIFY_COLLECTION_HOST_NAME = "collect.wingify.net"

    VWO_LOG_PREFIX = "VWO-SDK"
    WINGIFY_LOG_PREFIX = "Wingify-SDK"

    VWO_BRAND_DISPLAY_NAME = "VWO"
    WINGIFY_BRAND_DISPLAY_NAME = "Wingify"

    PLATFORM = "server"

    MAX_TRAFFIC_PERCENT = 100
    MAX_TRAFFIC_VALUE = 10000
    STATUS_RUNNING = "RUNNING"

    SEED_VALUE = 1
    MAX_EVENTS_PER_REQUEST = 5000
    DEFAULT_REQUEST_TIME_INTERVAL = 600
    DEFAULT_EVENTS_PER_REQUEST = 100

    AP = "server"

    SEED_URL = "https://example.com/seed"
    HTTP_PROTOCOL = "http"
    HTTPS_PROTOCOL = "https"

    SETTINGS = "settings"
    SETTINGS_EXPIRY = 10000000
    SETTINGS_TIMEOUT = 50000
    POLLING_INTERVAL = 600000

    SETTINGS_ENDPOINT = "/server-side/v2-settings"
    WEBHOOK_SETTINTS_ENDPOINT = "/server-side/v2-pull"
    LOCATION_ENDPOINT = "/getLocation"

    VWO_FS_ENVIRONMENT = "vwo_fs_environment"

    RANDOM_ALGO = 1

    VWO_META_MEG_KEY = "_vwo_meta_meg_"

    THREAD_POOL_MAX_WORKERS = 5
    SHOULD_USE_THREADING = True

    MAX_RETRIES = 3
    INITIAL_WAIT_TIME = 2
    PRODUCT_NAME = "fme"

    V2_SETTINGS = "v2-settings"
    POLLING = "polling"
    FLAG_DECISION_GIVEN = "FLAG_DECISION_GIVEN"
    NETWORK_CALL_FAILURE_AFTER_MAX_RETRIES = "NETWORK_CALL_FAILURE_AFTER_MAX_RETRIES"
    NETWORK_CALL_SUCCESS_WITH_RETRIES = "NETWORK_CALL_SUCCESS_WITH_RETRIES"
    IMPACT_ANALYSIS = "IMPACT_ANALYSIS"

    KEY_USER_ID = "userId"
    KEY_ALIAS_ID = "aliasId"

    VARIATION_IS_PART_OF_HOLDOUT = 1
    VARIATION_NOT_PART_OF_HOLDOUT = 2

    KEY_FORCED_USER_CHECK = "preSegmentationResult"

    INTERNAL_EVENTS_DEFAULT_SAMPLING_PERCENT_SERVER = 10.0
    INTERNAL_EVENTS_DEFAULT_ALWAYS_APPLY_SAMPLING = False
