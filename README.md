## VWO Feature Management and Experimentation SDK for Python

[![PyPI version](https://badge.fury.io/py/vwo-fme-python-sdk.svg)](https://pypi.org/project/vwo-fme-python-sdk)
[![CI](https://github.com/wingify/vwo-fme-python-sdk/workflows/CI/badge.svg?branch=master)](https://github.com/wingify/vwo-fme-python-sdk/actions?query=workflow%3ACI)
[![codecov](https://codecov.io/gh/wingify/vwo-fme-python-sdk/branch/master/graph/badge.svg?token=)](https://codecov.io/gh/wingify/vwo-fme-python-sdk)
[![License](https://img.shields.io/badge/License-Apache%202.0-blue.svg)](http://www.apache.org/licenses/LICENSE-2.0)

## Overview

The **VWO Feature Management and Experimentation SDK** (VWO FME Python SDK) enables python developers to integrate feature flagging and experimentation into their applications. This SDK provides full control over feature rollout, A/B testing, and event tracking, allowing teams to manage features dynamically and gain insights into user behavior.

## Requirements

* Works with Python: 3.6 onwards.

## Installation

It's recommended you use [virtualenv](https://virtualenv.pypa.io/en/latest/) to create isolated Python environments.

If SDK version less than 1.50.0, use the VWO snippet. If SDK version 1.50.0 or later, we recommend switching to the Wingify snippet

<details>
<summary>VWO (SDK version &lt; 1.50.0)</summary>

```bash
pip install vwo-fme-python-sdk
```

</details>

<details>
<summary>Wingify (SDK version &gt;= 1.50.0) — recommended</summary>

```bash
pip install wingify-fme-python-sdk
```

</details>

## Basic Usage Example

The following example demonstrates initializing the SDK with a VWO account ID and SDK key, setting a user context, checking if a feature flag is enabled, and tracking a custom event.

If SDK version less than 1.50.0, use the VWO snippet. If SDK version 1.50.0 or later, we recommend switching to the Wingify snippet

<details>
<summary>VWO (SDK version &lt; 1.50.0)</summary>

 ```python
from vwo import init

options = {
    'sdk_key': '32-alpha-numeric-sdk-key', # SDK Key
    'account_id': '123456' # VWO Account ID
}

vwo_client = init(options)

# set user context
user_context = {'id': 'unique_user_id'}
# returns a flag object
get_flag = vwo_client.get_flag('feature_key', user_context)
# check if flag is enabled
is_enabled = get_flag.is_enabled()
# get varible
int_var = get_flag.get_variable('int_variable_key', 'default_value')

# track event
vwo_client.track_event('event_name', user_context, event_properties)

# set attribute
vwo_client.set_attribute('attribute_key', 'attribute_value', user_context)
 ```

</details>

<details>
<summary>Wingify (SDK version &gt;= 1.50.0) — recommended</summary>

 ```python
from wingify import init

options = {
    'sdk_key': '32-alpha-numeric-sdk-key', # SDK Key
    'account_id': '123456' # Wingify Account ID
}

wingify_client = init(options)

# set user context
user_context = {'id': 'unique_user_id'}
# returns a flag object
get_flag = wingify_client.get_flag('feature_key', user_context)
# check if flag is enabled
is_enabled = get_flag.is_enabled()
# get varible
int_var = get_flag.get_variable('int_variable_key', 'default_value')

# track event
wingify_client.track_event('event_name', user_context, event_properties)

# set attribute
wingify_client.set_attribute('attribute_key', 'attribute_value', user_context)
 ```

</details>

## Utility Functions

### getUUID

The `getUUID` function generates a deterministic UUID for a given user and account combination. This utility function can be used without initializing the SDK, making it useful for generating consistent UUIDs across different parts of your application.

#### Function Signature

If SDK version less than 1.50.0, use the VWO snippet. If SDK version 1.50.0 or later, we recommend switching to the Wingify snippet

<details>
<summary>VWO (SDK version &lt; 1.50.0)</summary>

```python
vwo.getUUID(user_id: str, account_id: str) -> Optional[str]
```

</details>

<details>
<summary>Wingify (SDK version &gt;= 1.50.0) — recommended</summary>

```python
wingify.getUUID(user_id: str, account_id: str) -> Optional[str]
```

</details>

#### Parameters

| **Parameter** | **Description**                                    | **Required** | **Type** |
| ------------- | -------------------------------------------------- | ------------ | -------- |
| `user_id`     | The user's unique identifier.                      | Yes          | str      |
| `account_id`  | The VWO account ID associated with the user.        | Yes          | str      |

#### Return Value

- Returns a UUID string without dashes in uppercase format (e.g., `"A1B2C3D4E5F6G7H8I9J0K1L2M3N4O5P6"`)
- Returns `None` if either parameter is not a valid non-empty string

#### Example

If SDK version less than 1.50.0, use the VWO snippet. If SDK version 1.50.0 or later, we recommend switching to the Wingify snippet

<details>
<summary>VWO (SDK version &lt; 1.50.0)</summary>

```python
import vwo

# Generate UUID for a user
userId = 'user-123'
accountId = '123456'

uuid = vwo.getUUID(userId, accountId)

print('Generated UUID:', uuid)
# Output: Generated UUID: CC25A368ADA0542699EAD62489811105
```

</details>

<details>
<summary>Wingify (SDK version &gt;= 1.50.0) — recommended</summary>

```python
import wingify

# Generate UUID for a user
userId = 'user-123'
accountId = '123456'

uuid = wingify.getUUID(userId, accountId)

print('Generated UUID:', uuid)
# Output: Generated UUID: CC25A368ADA0542699EAD62489811105
```

</details>

#### Use Cases

- Generate consistent UUIDs for users across different services
- Create deterministic identifiers for analytics and tracking
- Generate UUIDs without requiring SDK initialization

## Advanced Configuration Options

To customize the SDK further, additional parameters can be passed to the `init()` API. Here's a table describing each option:

| **Parameter**                | **Description**                                                                                                                                             | **Required** | **Type** | **Example**                     |
| ---------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------- | ------------ | -------- | ------------------------------- |
| `account_id`                  | VWO Account ID for authentication.                                                                                                                          | Yes          | str   | `'123456'`                      |
| `sdk_key`                     | SDK key corresponding to the specific environment to initialize the VWO SDK Client. You can get this key from VWO Application.                              | Yes          | str   | `'32-alpha-numeric-sdk-key'`    |
| `poll_interval`               | Time interval for fetching updates from VWO servers (in milliseconds).                                                                                      | No           | int   | `60_000`                         |
| `gateway_service`             | Configuration for integrating VWO Gateway Service. Service.                                                                                   | No           | Dictionary   | see [Gateway](#gateway) section |
| `proxy_url`                  | Custom proxy URL for redirecting all SDK network requests through a proxy server.                                                                                | No           | str   | see [Proxy Url](#proxy-url) section     |
| `storage`                    | Custom storage connector for persisting user decisions and campaign data. data.                                                                                   | No           | Dictionary   | See [Storage](#storage) section |
| `logger`                     | Toggle log levels for more insights or for debugging purposes. You can also customize your own transport in order to have better control over log messages. | No           | Dictionary   | See [Logger](#logger) section   |
| `integrations`               | Callback function for integrating with third-party analytics services.                                                                                      | No           | Function | See [Integrations](#integrations) section |
| `batch_event_data`             | Configuration for batch event processing to optimize network requests                                                                                       | No           | Dictionary   | See [Batch Events](#batch-events) section |
| `threading`                  | Toggle threading for better (enabled by default) performance.                                                                               | No           | Dictionary     | See [Threading](#threading) section |
| `is_aliasing_enabled`         | Enable user aliasing functionality. Requires gateway service to be configured.                                                                              | No           | Boolean  | see [UserAliasing](#user-aliasing) section                        |
| `on_status`                  | Callback for SDK start updates. Each update is a status name such as `SDK_INITIALIZED`.                                                                      | No           | Function | See [SDK Status](#sdk-status) section         |

### SDK Status

Pass `on_status` to `init()` to hear when the SDK starts. You get `SDK_INITIALIZING`, then `SDK_INITIALIZED` if ready, or `SDK_INIT_FAILED` if start failed. If start failed because settings could not be fetched or failed schema validation, `init()` still returns the client. Missing `sdk_key` / `account_id` still returns `None`, and `on_status` still receives `SDK_INIT_FAILED`. If `on_status` throws, init still continues.

Call `get_status()` any time to read the current status. After a good start it stays `SDK_INITIALIZED`. If init failed and a later `update_settings()` call loads valid settings, `get_status()` becomes `SDK_INITIALIZED`.

Example usage:

If SDK version less than 1.50.0, use the VWO snippet. If SDK version 1.50.0 or later, we recommend switching to the Wingify snippet

<details>
<summary>VWO (SDK version &lt; 1.50.0)</summary>

```python
from vwo import init, SdkStatusCodeEnum

def on_status(status):
    print(status)
    # SDK_INITIALIZING, SDK_INITIALIZED, SDK_INIT_FAILED

vwo_client = init({
    'account_id': '123456',
    'sdk_key': '32-alpha-numeric-sdk-key',
    'on_status': on_status,
})

status = vwo_client.get_status()
print(status == SdkStatusCodeEnum.SDK_INITIALIZED)  # True
```

</details>

<details>
<summary>Wingify (SDK version &gt;= 1.50.0) — recommended</summary>

```python
from wingify import init, SdkStatusCodeEnum

def on_status(status):
    print(status)
    # SDK_INITIALIZING, SDK_INITIALIZED, SDK_INIT_FAILED

wingify_client = init({
    'account_id': '123456',
    'sdk_key': '32-alpha-numeric-sdk-key',
    'on_status': on_status,
})

status = wingify_client.get_status()
print(status == SdkStatusCodeEnum.SDK_INITIALIZED)  # True
```

</details>

### User Context

The `context` uniquely identifies users and is crucial for consistent feature rollouts. A typical `context` is a dictionary that includes an `id` key for identifying the user. It can also include other attributes that can be used for targeting and segmentation, such as `custom_variables`, `custom_attributes`, `user_agent`, and `ip_address`.

`custom_attributes` are matched by the `custom_attribute` operator in campaign, feature, and holdout segments, with the same operators as custom variables. When campaign pre-segmentation passes, the campaign has no segment, or the user is forced to a variation, every pair is included on the variation-shown event so VWO reports can be segmented on those values. Holdout impressions include every custom attribute for both in holdout and not in holdout, because both counts appear in reports. Impact analysis impressions include every custom attribute for both Flag On and Flag Off, because both groups are counted. If the same key is also in `custom_variables`, the custom variable value is sent.

#### Parameters Table

The following table explains all the parameters in the `context` dictionary:

| **Parameter**     | **Description**                                                            | **Required** | **Type** |
| ----------------- | -------------------------------------------------------------------------- | ------------ | -------- |
| `id`              | Unique identifier for the user.                                            | Yes          | str   |
| `custom_variables` | Custom variables for targeting.                                            | No           | Dict |
| `custom_attributes` | Custom attributes for targeting. See [User Context](#user-context). | No           | Dict |
| `post_segmentation_variables` | Keys to send as visitor properties on the variation-shown event. Values are read from custom variables first, then custom attributes. | No | List |
| `user_agent`       | User agent string for identifying the user's browser and operating system. | No           | str   |
| `ip_address`       | IP address of the user.                                                    | No           | str   |
| `session_id`       | Session ID for connecting server-side decisions with client-side sessions. | No           | int   |

#### Example

```python
context = {
    'id': 'unique_user_id',
    'custom_variables': {
        'age': 25,
        'location': 'US'
    },
    'custom_attributes': {
        'plan': 'gold'
    },
    'user_agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36',
    'ip_address': '1.1.1.1',
    'session_id': 1697123456,  # Optional: Custom session ID for web client integration
    'platformVariables': {
        # Reference example only:.
        # In production, fetch campaign assignments using script run in frontend and pass that object to backend as webTestingCampaigns.
        'webTestingCampaigns': '{"122":"1","130":"2"}'
    }
}
```

## Web testing pre-segmentation

Server-side flag decisions can align with **Web Testing** (browser) experiments. **Campaign assignments are typically read on the frontend** (for example, VWO cookies) and sent to your server; pass them in `platformVariables.webTestingCampaigns` as a map of **campaign ID -> variation ID** (strings), or as a **JSON string** of that object.

Pre-segment rules in the VWO dashboard can use the **`campaignVariation`** operator:

| Operand pattern | Meaning |
| --------------- | ------- |
| `C` | User is in campaign `C` (any variation). |
| `!C` | User is **not** in campaign `C`. |
| `C_V` | User is in campaign `C` with variation `V`. |
| `C_!V` | User is in campaign `C` and assigned variation is **not** `V`. |

Rollout rules evaluate pre-segments from the **first variation** only; AB/testing rules use **campaign-level** segments.

## Session Management

The SDK provides automatic session management capabilities to enable seamless integration with VWO's web client testing campaigns. Session IDs are automatically generated and managed to connect server-side feature flag decisions with client-side user sessions.

### Automatic Session ID Generation

Session IDs are automatically generated using Unix timestamps when not explicitly provided in the context. This ensures consistent session tracking across all feature flag evaluations and event tracking.

### Session ID Access

You can access and manage session IDs through the following methods:

- **Get Session ID from Flag**: Use `get_flag.get_session_id()` to retrieve the session ID used for a specific feature flag evaluation
- **Set Custom Session ID**: Set `session_id` in your context dictionary to use a custom session ID (useful for matching web client sessions)

### Example Usage

If SDK version less than 1.50.0, use the VWO snippet. If SDK version 1.50.0 or later, we recommend switching to the Wingify snippet

<details>
<summary>VWO (SDK version &lt; 1.50.0)</summary>

```python
from vwo import init

options = {
    'sdk_key': '32-alpha-numeric-sdk-key',
    'account_id': '123456'
}

vwo_client = init(options)

# Session ID is automatically generated if not provided
context = {'id': 'user-123'}
flag = vwo_client.get_flag('feature-key', context)

# Access the session ID to pass to web client for session recording
session_id = flag.get_session_id()
print(f"Session ID for web client: {session_id}")
```

</details>

<details>
<summary>Wingify (SDK version &gt;= 1.50.0) — recommended</summary>

```python
from wingify import init

options = {
    'sdk_key': '32-alpha-numeric-sdk-key',
    'account_id': '123456'
}

wingify_client = init(options)

# Session ID is automatically generated if not provided
context = {'id': 'user-123'}
flag = wingify_client.get_flag('feature-key', context)

# Access the session ID to pass to web client for session recording
session_id = flag.get_session_id()
print(f"Session ID for web client: {session_id}")
```

</details>

You can also explicitly set a session ID to match a web client session:

If SDK version less than 1.50.0, use the VWO snippet. If SDK version 1.50.0 or later, we recommend switching to the Wingify snippet

<details>
<summary>VWO (SDK version &lt; 1.50.0)</summary>

```python
from vwo import init

vwo_client = init(options)

context_with_session = {
    'id': 'user-123',
    'session_id': 1697123456  # Custom session ID matching web client
}

flag = vwo_client.get_flag('feature-key', context_with_session)
```

</details>

<details>
<summary>Wingify (SDK version &gt;= 1.50.0) — recommended</summary>

```python
from wingify import init

wingify_client = init(options)

context_with_session = {
    'id': 'user-123',
    'session_id': 1697123456  # Custom session ID matching web client
}

flag = wingify_client.get_flag('feature-key', context_with_session)
```

</details>

This enhancement enables seamless integration between server-side feature flag decisions and client-side session recording, allowing for comprehensive user behavior analysis across both server and client environments.

### Basic Feature Flagging

Feature Flags serve as the foundation for all testing, personalization, and rollout rules within FME.
To implement a feature flag, first use the `get_flag()` method to retrieve the flag configuration.
The `get_flag()` method provides a simple way to check if a feature is enabled for a specific user and access its variables. It returns a `GetFlag` object that contains methods like `is_enabled()` for checking the feature's status and `get_variable()` for retrieving any associated variables.

| Parameter    | Description                                                      | Required | Type        |
| ------------ | ---------------------------------------------------------------- | -------- | ----------- |
| `feature_key` | Unique identifier of the feature flag                            | Yes      | str      |
| `context`    | Dictionary containing user identification and contextual information | Yes      | Dict  |

Example usage:

If SDK version less than 1.50.0, use the VWO snippet. If SDK version 1.50.0 or later, we recommend switching to the Wingify snippet

<details>
<summary>VWO (SDK version &lt; 1.50.0)</summary>

```python
feature_flag = vwo_client.get_flag("feature_key", context)
is_enabled = feature_flag.is_enabled()

if is_enabled:
  print("Feature is enabled!")

  # Get and use feature variable with type safety
  variable_value = feature_flag.get_variable('feature_variable', 'default_value')
  print("Variable value: " + variable_value)
else:
  print("Feature is not enabled!")
```

</details>

<details>
<summary>Wingify (SDK version &gt;= 1.50.0) — recommended</summary>

```python
feature_flag = wingify_client.get_flag("feature_key", context)
is_enabled = feature_flag.is_enabled()

if is_enabled:
  print("Feature is enabled!")

  # Get and use feature variable with type safety
  variable_value = feature_flag.get_variable('feature_variable', 'default_value')
  print("Variable value: " + variable_value)
else:
  print("Feature is not enabled!")
```

</details>

### Custom Event Tracking

Feature flags can be enhanced with connected metrics to track key performance indicators (KPIs) for your features. These metrics help measure the effectiveness of your testing rules by comparing control versus variation performance, and evaluate the impact of personalization and rollout campaigns. Use the `track_event()` method to track custom events like conversions, user interactions, and other important metrics:

| Parameter         | Description                                                            | Required | Type        |
| ----------------- | ---------------------------------------------------------------------- | -------- | ----------- |
| `event_name`       | Name of the event you want to track                                    | Yes      | str      |
| `context`         | Dictionary containing user identification and contextual information       | Yes      | Dict  |
| `event_properties` | Additional properties/metadata associated with the event               | No       | Dict |

Example usage:

If SDK version less than 1.50.0, use the VWO snippet. If SDK version 1.50.0 or later, we recommend switching to the Wingify snippet

<details>
<summary>VWO (SDK version &lt; 1.50.0)</summary>

```python
vwo_client.track_event('event_name', context, event_properties)
```

</details>

<details>
<summary>Wingify (SDK version &gt;= 1.50.0) — recommended</summary>

```python
wingify_client.track_event('event_name', context, event_properties)
```

</details>

### Pushing Attributes

User attributes provide rich contextual information about users, enabling powerful personalization. The `set_attribute()` method in VWOClient provides a simple way to associate these attributes with users in VWO for advanced segmentation. The method accepts an attribute key, value, and dictionary containing the user information. Here's what you need to know about the method parameters:

| Parameter        | Description                                                            | Required | Type        |
| ---------------- | ---------------------------------------------------------------------- | -------- | ----------- |
| `attribute_key`   | The unique identifier/name of the attribute you want to set            | Yes      | str      |
| `attribute_value` | The value to be assigned to the attribute                              | Yes      | Any      |
| `context`        | Dictionary containing user identification and other contextual information | Yes      | Dict  |

Example usage:

If SDK version less than 1.50.0, use the VWO snippet. If SDK version 1.50.0 or later, we recommend switching to the Wingify snippet

<details>
<summary>VWO (SDK version &lt; 1.50.0)</summary>

```python
vwo_client.set_attribute('attribute_key', 'attribute_value', context)
```

</details>

<details>
<summary>Wingify (SDK version &gt;= 1.50.0) — recommended</summary>

```python
wingify_client.set_attribute('attribute_key', 'attribute_value', context)
```

</details>

### Polling Interval Adjustment

The `poll_interval` is an optional parameter that allows the SDK to automatically fetch and update settings from the VWO server at specified intervals. The polling interval can be configured in three ways:

1. Set via SDK options: If `poll_interval` is specified in the initialization options (must be >= 1000 milliseconds), that interval will be used
2. VWO Application Settings: If configured in your VWO application settings, that interval will be used
3. Default Fallback: If neither of the above is set, a 10 minute (600,000 milliseconds) polling interval is used

Setting this parameter ensures your application always uses the latest configuration by periodically checking for and applying any updates.

If SDK version less than 1.50.0, use the VWO snippet. If SDK version 1.50.0 or later, we recommend switching to the Wingify snippet

<details>
<summary>VWO (SDK version &lt; 1.50.0)</summary>

```python
options = {
    'sdk_key': '32-alpha-numeric-sdk-key', # SDK Key
    'account_id': '123456', # VWO Account ID
    'poll_interval': 60000 # Set the poll interval to 60 seconds
}

vwo_client = init(options)
```

</details>

<details>
<summary>Wingify (SDK version &gt;= 1.50.0) — recommended</summary>

```python
options = {
    'sdk_key': '32-alpha-numeric-sdk-key', # SDK Key
    'account_id': '123456', # Wingify Account ID
    'poll_interval': 60000 # Set the poll interval to 60 seconds
}

wingify_client = init(options)
```

</details>

### Gateway

The VWO FME Gateway Service is an optional but powerful component that enhances VWO's Feature Management and Experimentation (FME) SDKs. It acts as a critical intermediary for pre-segmentation capabilities based on user location and user agent (UA). By deploying this service within your infrastructure, you benefit from minimal latency and strengthened security for all FME operations.

#### Why Use a Gateway?

The Gateway Service is required in the following scenarios:

- When using pre-segmentation features based on user location or user agent.
- For applications requiring advanced targeting capabilities.
- It's mandatory when using any thin-client SDK (e.g., Go).

#### How to Use the Gateway

The gateway can be customized by passing the `gateway_service` parameter in the `init` configuration.

If SDK version less than 1.50.0, use the VWO snippet. If SDK version 1.50.0 or later, we recommend switching to the Wingify snippet

<details>
<summary>VWO (SDK version &lt; 1.50.0)</summary>

```python
options = {
    'sdk_key': '32-alpha-numeric-sdk-key', # SDK Key
    'account_id': '123456', # VWO Account ID
    'gateway_service': {
        'url': 'http://custom.gateway.com'
    }
}
vwo_client = init(options)
```

</details>

<details>
<summary>Wingify (SDK version &gt;= 1.50.0) — recommended</summary>

```python
options = {
    'sdk_key': '32-alpha-numeric-sdk-key', # SDK Key
    'account_id': '123456', # Wingify Account ID
    'gateway_service': {
        'url': 'http://custom.gateway.com'
    }
}
wingify_client = init(options)
```

</details>

### User Aliasing

User aliasing allows you to create consistent user experiences across different user identifiers. This is useful when users can be identified by multiple IDs (e.g., anonymous ID, authenticated ID, email), and you want to maintain consistent feature flag decisions across these identifiers.

#### Prerequisites

User aliasing requires:

1. **Gateway Service**: Must be configured and running. See [Gateway](#gateway) section for more details.
2. **Aliasing Enabled**: Must be set to `True` in initialization options.

#### Configuration

To enable user aliasing, configure both the gateway service and the aliasing flag:

If SDK version less than 1.50.0, use the VWO snippet. If SDK version 1.50.0 or later, we recommend switching to the Wingify snippet

<details>
<summary>VWO (SDK version &lt; 1.50.0)</summary>

```python
from vwo import init

options = {
    'sdk_key': '32-alpha-numeric-sdk-key', # SDK Key
    'account_id': '123456', # VWO Account ID
    # set gateway service
    'gateway_service': {
        'url': 'http://custom.gateway.com'
    },
    # enable aliasing
    'is_aliasing_enabled': True,
}

vwo_client = init(options)
```

</details>

<details>
<summary>Wingify (SDK version &gt;= 1.50.0) — recommended</summary>

```python
from wingify import init

options = {
    'sdk_key': '32-alpha-numeric-sdk-key', # SDK Key
    'account_id': '123456', # Wingify Account ID
    # set gateway service
    'gateway_service': {
        'url': 'http://custom.gateway.com'
    },
    # enable aliasing
    'is_aliasing_enabled': True,
}

wingify_client = init(options)
```

</details>

#### Setting User Alias

Use the `set_alias()` method to create an alias relationship between a user ID and an alias ID:

If SDK version less than 1.50.0, use the VWO snippet. If SDK version 1.50.0 or later, we recommend switching to the Wingify snippet

<details>
<summary>VWO (SDK version &lt; 1.50.0)</summary>

```python
# Method 1: Using user ID and alias ID directly
is_alias_set = vwo_client.set_alias('user-123', 'alias-456')

# Method 2: Using context dict and alias ID
context = {'id': 'user-123'}
is_alias_set = vwo_client.set_alias(context, 'alias-456')
```

</details>

<details>
<summary>Wingify (SDK version &gt;= 1.50.0) — recommended</summary>

```python
# Method 1: Using user ID and alias ID directly
is_alias_set = wingify_client.set_alias('user-123', 'alias-456')

# Method 2: Using context dict and alias ID
context = {'id': 'user-123'}
is_alias_set = wingify_client.set_alias(context, 'alias-456')
```

</details>

### Proxy URL

The `proxy_url` parameter allows you to redirect all SDK network calls through a custom proxy server. This feature enables you to route all SDK network requests (settings, tracking, etc.) through your own proxy server, providing better control over network traffic and security.

#### How to Use Proxy URL

The proxy URL can be configured by passing the `proxy_url` parameter in the `init` configuration.

If SDK version less than 1.50.0, use the VWO snippet. If SDK version 1.50.0 or later, we recommend switching to the Wingify snippet

<details>
<summary>VWO (SDK version &lt; 1.50.0)</summary>

```python
options = {
    'sdk_key': '32-alpha-numeric-sdk-key', # SDK Key
    'account_id': '123456', # VWO Account ID
    'proxy_url': 'http://custom.proxy.com'
}

vwo_client = init(options)
```

</details>

<details>
<summary>Wingify (SDK version &gt;= 1.50.0) — recommended</summary>

```python
options = {
    'sdk_key': '32-alpha-numeric-sdk-key', # SDK Key
    'account_id': '123456', # Wingify Account ID
    'proxy_url': 'http://custom.proxy.com'
}

wingify_client = init(options)
```

</details>

**Note:** If both `gateway_service` and `proxy_url` are provided, the SDK will give preference to the `gateway_service` for all network requests.

### Storage

The SDK operates in a stateless mode by default, meaning each `get_flag` call triggers a fresh evaluation of the flag against the current user context.

To optimize performance and maintain consistency, you can implement a custom storage mechanism by passing a `storage` parameter during initialization. This allows you to persist feature flag decisions in your preferred database system (like Redis, MongoDB, or any other data store).

Key benefits of implementing storage:

- Improved performance by caching decisions
- Consistent user experience across sessions
- Reduced load on your application

The storage mechanism ensures that once a decision is made for a user, it remains consistent even if campaign settings are modified in the VWO Application. This is particularly useful for maintaining a stable user experience during A/B tests and feature rollouts.

If SDK version less than 1.50.0, use the VWO snippet. If SDK version 1.50.0 or later, we recommend switching to the Wingify snippet

<details>
<summary>VWO (SDK version &lt; 1.50.0)</summary>

```python
from vwo import StorageConnector
class UserStorage(StorageConnector):
    def get(self, key: str, user_id: str):
        return client_db.get(f"{key}_{user_id}")

    def set(self, value: dict):
        key = f"{value.get('featureKey')}_{value.get('userId')}"
        client_db[key] = {
            'rolloutKey': value.get('rolloutKey'),
            'rolloutVariationId': value.get('rolloutVariationId'),
            'rolloutId': value.get('rolloutId'),
            'experimentKey': value.get('experimentKey'),
            'experimentVariationId': value.get('experimentVariationId'),
            'experimentId': value.get('experimentId'),
        }
        return True
        
options = {
    'sdk_key': '32-alpha-numeric-sdk-key', # SDK Key
    'account_id': '123456', # VWO Account ID
    'storage': UserStorage()
}

vwo_client = init(options)
```

</details>

<details>
<summary>Wingify (SDK version &gt;= 1.50.0) — recommended</summary>

```python
from wingify import StorageConnector
class UserStorage(StorageConnector):
    def get(self, key: str, user_id: str):
        return client_db.get(f"{key}_{user_id}")

    def set(self, value: dict):
        key = f"{value.get('featureKey')}_{value.get('userId')}"
        client_db[key] = {
            'rolloutKey': value.get('rolloutKey'),
            'rolloutVariationId': value.get('rolloutVariationId'),
            'rolloutId': value.get('rolloutId'),
            'experimentKey': value.get('experimentKey'),
            'experimentVariationId': value.get('experimentVariationId'),
            'experimentId': value.get('experimentId'),
        }
        return True
        
options = {
    'sdk_key': '32-alpha-numeric-sdk-key', # SDK Key
    'account_id': '123456', # Wingify Account ID
    'storage': UserStorage()
}

wingify_client = init(options)
```

</details>

### Integrations
VWO FME SDKs provide seamless integration with third-party tools like analytics platforms, monitoring services, customer data platforms (CDPs), and messaging systems. This is achieved through a simple yet powerful callback mechanism that receives VWO-specific properties and can forward them to any third-party tool of your choice.

If SDK version less than 1.50.0, use the VWO snippet. If SDK version 1.50.0 or later, we recommend switching to the Wingify snippet

<details>
<summary>VWO (SDK version &lt; 1.50.0)</summary>

```python
def callback(properties):
    # properties will contain all the required VWO specific information
    print(properties)

options = {
    'sdk_key': '32-alpha-numeric-sdk-key', # SDK Key
    'account_id': '12345', # VWO Account ID
    'integrations': {
        'callback': callback
    }
}
vwo_client = init(options)
```

</details>

<details>
<summary>Wingify (SDK version &gt;= 1.50.0) — recommended</summary>

```python
def callback(properties):
    # properties will contain all the required Wingify specific information
    print(properties)

options = {
    'sdk_key': '32-alpha-numeric-sdk-key', # SDK Key
    'account_id': '12345', # Wingify Account ID
    'integrations': {
        'callback': callback
    }
}
wingify_client = init(options)
```

</details>

### Logger

VWO by default logs all `ERROR` level messages to your server console.
To gain more control over VWO's logging behaviour, you can use the `logger` parameter in the `init` configuration.

| **Parameter** | **Description**                        | **Required** | **Type** | **Default Value** |
| ------------- | -------------------------------------- | ------------ | -------- | ----------------- |
| `level`       | Log level to control verbosity of logs | Yes          | str   | `ERROR`           |
| `prefix`      | Custom prefix for log messages         | No           | str   | `VWO-SDK`             |
| `transport`      | Custom logger implementation	         | No           | object   |  See example below           |

#### Example 1: Set log level to control verbosity of logs

If SDK version less than 1.50.0, use the VWO snippet. If SDK version 1.50.0 or later, we recommend switching to the Wingify snippet

<details>
<summary>VWO (SDK version &lt; 1.50.0)</summary>

```python
options = {
    'account_id': '123456', # VWO Account ID
    'sdk_key': '32-alpha-numeric-sdk-key', # SDK Key
    'logger': {
        'level': 'DEBUG'
    }
}
vwo_client = init(options)
```

</details>

<details>
<summary>Wingify (SDK version &gt;= 1.50.0) — recommended</summary>

```python
options = {
    'account_id': '123456', # Wingify Account ID
    'sdk_key': '32-alpha-numeric-sdk-key', # SDK Key
    'logger': {
        'level': 'DEBUG'
    }
}
wingify_client = init(options)
```

</details>

#### Example 2: Add custom prefix to log messages for easier identification

If SDK version less than 1.50.0, use the VWO snippet. If SDK version 1.50.0 or later, we recommend switching to the Wingify snippet

<details>
<summary>VWO (SDK version &lt; 1.50.0)</summary>

```python
options = {
    'account_id': '123456', # VWO Account ID
    'sdk_key': '32-alpha-numeric-sdk-key', # SDK Key
    'logger': {
        'level': 'DEBUG',
        'prefix': 'CUSTOM LOG PREFIX'
    }
}
vwo_client = init(options)
```

</details>

<details>
<summary>Wingify (SDK version &gt;= 1.50.0) — recommended</summary>

```python
options = {
    'account_id': '123456', # Wingify Account ID
    'sdk_key': '32-alpha-numeric-sdk-key', # SDK Key
    'logger': {
        'level': 'DEBUG',
        'prefix': 'CUSTOM LOG PREFIX'
    }
}
wingify_client = init(options)
```

</details>

#### Example 3: Implement custom transport to handle logs your way

The `transport` parameter allows you to implement custom logging behavior by providing your own logging functions. You can define handlers for different log levels (`debug`, `info`, `warn`, `error`, `trace`) to process log messages according to your needs.

For example, you could:

- Send logs to a third-party logging service
- Write logs to a file
- Format log messages differently
- Filter or transform log messages
- Route different log levels to different destinations

The transport object should implement handlers for the log levels you want to customize. Each handler receives the log message as a parameter.

For single transport you can use the `transport` parameter. For example:

If SDK version less than 1.50.0, use the VWO snippet. If SDK version 1.50.0 or later, we recommend switching to the Wingify snippet

<details>
<summary>VWO (SDK version &lt; 1.50.0)</summary>

```python
from vwo import init

class CustomTransport:
    def __init__(self, config):
        self.level = config.get('level', "ERROR")
        self.config = config

    def log(self, level, message):
        # your custom implementation here

options = {
    'sdk_key': '32-alpha-numeric-sdk-key', # SDK Key
    'account_id': '123456', # VWO Account ID
    'logger': {
        'transport': CustomTransport({'level': 'INFO'})
    }
}

vwo_client = init(options)
```

</details>

<details>
<summary>Wingify (SDK version &gt;= 1.50.0) — recommended</summary>

```python
from wingify import init

class CustomTransport:
    def __init__(self, config):
        self.level = config.get('level', "ERROR")
        self.config = config

    def log(self, level, message):
        # your custom implementation here

options = {
    'sdk_key': '32-alpha-numeric-sdk-key', # SDK Key
    'account_id': '123456', # Wingify Account ID
    'logger': {
        'transport': CustomTransport({'level': 'INFO'})
    }
}

wingify_client = init(options)
```

</details>

For multiple transports you can use the `transports` parameter. For example:

If SDK version less than 1.50.0, use the VWO snippet. If SDK version 1.50.0 or later, we recommend switching to the Wingify snippet

<details>
<summary>VWO (SDK version &lt; 1.50.0)</summary>

```python
from vwo import init

class CustomTransportForInfo:
    def __init__(self, config):
        self.level = config.get('level', "INFO")
        self.config = config

    def log(self, level, message):
        # your custom implementation here

class CustomTransportForError:
    def __init__(self, config):
        self.level = config.get('level', "ERROR")
        self.config = config

    def log(self, level, message):
        # your custom implementation here

options = {
    'sdk_key': '32-alpha-numeric-sdk-key', # SDK Key
    'account_id': '123456', # VWO Account ID
    'logger': {
        'transports': [
            CustomTransportForInfo({'level': 'INFO'}),
            CustomTransportForError({'level': 'ERROR'})
        ]
    }
}

vwo_client = init(options)
```

</details>

<details>
<summary>Wingify (SDK version &gt;= 1.50.0) — recommended</summary>

```python
from wingify import init

class CustomTransportForInfo:
    def __init__(self, config):
        self.level = config.get('level', "INFO")
        self.config = config

    def log(self, level, message):
        # your custom implementation here

class CustomTransportForError:
    def __init__(self, config):
        self.level = config.get('level', "ERROR")
        self.config = config

    def log(self, level, message):
        # your custom implementation here

options = {
    'sdk_key': '32-alpha-numeric-sdk-key', # SDK Key
    'account_id': '123456', # Wingify Account ID
    'logger': {
        'transports': [
            CustomTransportForInfo({'level': 'INFO'}),
            CustomTransportForError({'level': 'ERROR'})
        ]
    }
}

wingify_client = init(options)
```

</details>

### Threading

The SDK leverages threading to efficiently manage concurrent operations. Threading is enabled by default, but can be disabled by configuring the `threading` parameter during initialization. This gives you control over the SDK's concurrency behavior based on your application's needs.

| Parameter | Description | Required | Type | Default |
| --------- | ----------- | -------- | ---- | ------- |
| `enabled` | Enable or disable threading. | No | Boolean | `true` |
| `max_workers` | Maximum number of threads to use. | No | Integer | `5` |

#### Disable Threading

When threading is disabled, all tracking calls will block the main execution thread until they complete. This means your application will wait for each VWO operation before continuing.

Example showing blocking behavior:

If SDK version less than 1.50.0, use the VWO snippet. If SDK version 1.50.0 or later, we recommend switching to the Wingify snippet

<details>
<summary>VWO (SDK version &lt; 1.50.0)</summary>

```python
# By disabling threading, the SDK will wait for the response from the server for each tracking call.
from vwo import init

options = {
    'sdk_key': '32-alpha-numeric-sdk-key', # SDK Key
    'account_id': '123456', # VWO Account ID
    'threading': {
        'enabled': False
    }
}

vwo_client = init(options)
```

</details>

<details>
<summary>Wingify (SDK version &gt;= 1.50.0) — recommended</summary>

```python
# By disabling threading, the SDK will wait for the response from the server for each tracking call.
from wingify import init

options = {
    'sdk_key': '32-alpha-numeric-sdk-key', # SDK Key
    'account_id': '123456', # Wingify Account ID
    'threading': {
        'enabled': False
    }
}

wingify_client = init(options)
```

</details>

#### Enable Threading (Default)

Threading in the VWO SDK provides several important benefits:

1. **Asynchronous Event Tracking**: When enabled, all tracking calls are processed asynchronously in the background. This prevents these network calls from blocking your application's main execution flow.

2. **Improved Performance**: By processing tracking and network operations in separate threads, your application remains responsive and can continue serving user requests without waiting for VWO operations to complete.

Example of how threading improves performance:
- Without threading: Each tracking call blocks until the server responds
- With threading: Tracking calls return immediately while processing happens in background

The SDK uses a thread pool to manage these concurrent operations efficiently. The default pool size of 5 threads is suitable for most applications, but you can adjust it based on your needs:

If SDK version less than 1.50.0, use the VWO snippet. If SDK version 1.50.0 or later, we recommend switching to the Wingify snippet

<details>
<summary>VWO (SDK version &lt; 1.50.0)</summary>

```python
# By default, threading is enabled and the max_workers is set to 5.
# you can customize the max_workers by passing the max_workers parameter in the threading configuration.
from vwo import init

options = {
    'sdk_key': '32-alpha-numeric-sdk-key', # SDK Key
    'account_id': '123456', # VWO Account ID
    'threading': {
        'enabled': True,
        'max_workers': 10
    }
}

vwo_client = init(options)
```

</details>

<details>
<summary>Wingify (SDK version &gt;= 1.50.0) — recommended</summary>

```python
# By default, threading is enabled and the max_workers is set to 5.
# you can customize the max_workers by passing the max_workers parameter in the threading configuration.
from wingify import init

options = {
    'sdk_key': '32-alpha-numeric-sdk-key', # SDK Key
    'account_id': '123456', # Wingify Account ID
    'threading': {
        'enabled': True,
        'max_workers': 10
    }
}

wingify_client = init(options)
```

</details>

### Batch Events

The `batch_event_data` configuration allows you to optimize network requests by batching multiple events together. This is particularly useful for high-traffic applications where you want to reduce the number of API calls.

| **Parameter**         | **Description**                                                         | **Required** | **Type** | **Default** |
| --------------------- | ----------------------------------------------------------------------- | ------------ | -------- | ----------- |
| `request_time_interval` | Time interval (in seconds) after which events are flushed to the server | No           | Number   | `600`       |
| `events_per_request`    | Maximum number of events to batch together before sending to the server | No           | Number   | `100`       |
| `flush_callback`       | Callback function to be executed after events are flushed               | No           | Function | See example |

Example usage:

If SDK version less than 1.50.0, use the VWO snippet. If SDK version 1.50.0 or later, we recommend switching to the Wingify snippet

<details>
<summary>VWO (SDK version &lt; 1.50.0)</summary>

```python
from vwo import init

def event_flush_callback(error, payload):
    # your implementation here

options = {
    'sdk_key': '32-alpha-numeric-sdk-key', # SDK Key
    'account_id': '123456', # VWO Account ID
    'batch_event_data': {
        'events_per_request': 100,  # Send up to 100 events per request
        'request_time_interval': 60, # Flush events every 60 seconds
        'flush_callback': event_flush_callback
    }
}

vwo_client = init(options)
```

</details>

<details>
<summary>Wingify (SDK version &gt;= 1.50.0) — recommended</summary>

```python
from wingify import init

def event_flush_callback(error, payload):
    # your implementation here

options = {
    'sdk_key': '32-alpha-numeric-sdk-key', # SDK Key
    'account_id': '123456', # Wingify Account ID
    'batch_event_data': {
        'events_per_request': 100,  # Send up to 100 events per request
        'request_time_interval': 60, # Flush events every 60 seconds
        'flush_callback': event_flush_callback
    }
}

wingify_client = init(options)
```

</details>

You can also manually flush events using the `flush_events()` method:

If SDK version less than 1.50.0, use the VWO snippet. If SDK version 1.50.0 or later, we recommend switching to the Wingify snippet

<details>
<summary>VWO (SDK version &lt; 1.50.0)</summary>

```python
vwo_client.flush_events()
```

</details>

<details>
<summary>Wingify (SDK version &gt;= 1.50.0) — recommended</summary>

```python
wingify_client.flush_events()
```

</details>


### Custom Bucketing Seed

This option allows you to override the default bucketing behavior (which uses `userId`) and specify a custom seed for bucketing users into variations. This is useful when you want to ensure consistent variation assignments across different user IDs (e.g., maintaining the same experience for a group of users).

To use this feature, provide the `bucketingSeed` in the user context.

If SDK version less than 1.50.0, use the VWO snippet. If SDK version 1.50.0 or later, we recommend switching to the Wingify snippet

<details>
<summary>VWO (SDK version &lt; 1.50.0)</summary>

```python
from vwo import init

options = {
    'sdk_key': '32-alpha-numeric-sdk-key', # SDK Key
    'account_id': '123456', # VWO Account ID
}

vwo_client = init(options)

# Pass bucketingSeed in context
user_context = {
    'id': 'unique_user_id',
    'bucketingSeed': 'group_id_123' # This value will be used for bucketing
}

# The user will be bucketed based on 'group_id_123' instead of 'unique_user_id'
get_flag = vwo_client.get_flag('feature_key', user_context)
```

</details>

<details>
<summary>Wingify (SDK version &gt;= 1.50.0) — recommended</summary>

```python
from wingify import init

options = {
    'sdk_key': '32-alpha-numeric-sdk-key', # SDK Key
    'account_id': '123456', # Wingify Account ID
}

wingify_client = init(options)

# Pass bucketingSeed in context
user_context = {
    'id': 'unique_user_id',
    'bucketingSeed': 'group_id_123' # This value will be used for bucketing
}

# The user will be bucketed based on 'group_id_123' instead of 'unique_user_id'
get_flag = wingify_client.get_flag('feature_key', user_context)
```

</details>

## Local development

```bash
python setup.py develop
```

## Running Unit Tests

```bash
python setup.py test
```

## Authors

* [Abhishek Joshi](https://github.com/Abhi591)

### Version History

The version history tracks changes, improvements, and bug fixes in each version. For a full history, see the [CHANGELOG.md](https://github.com/wingify/vwo-fme-python-sdk/blob/master/CHANGELOG.md).

## Contributing

We welcome contributions to improve this SDK! Please read our [contributing guidelines](https://github.com/wingify/vwo-fme-python-sdk/blob/master/CONTRIBUTING.md) before submitting a PR.


## Code of Conduct

Our [Code of Conduct](https://github.com/wingify/vwo-fme-python-sdk/blob/master/CODE_OF_CONDUCT.md) outlines expectations for all contributors and maintainers.

## License

[Apache License, Version 2.0](https://github.com/wingify/vwo-fme-python-sdk/blob/master/LICENSE)

Copyright 2024-2026 Wingify Software Pvt. Ltd.
