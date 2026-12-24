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


from typing import Callable, Optional

from wingify.enums.sdk_status_code_enum import SdkStatusCodeEnum


def notify_sdk_status(
    on_status: Optional[Callable[[str], None]],
    status_code: SdkStatusCodeEnum,
) -> None:
    """Invoke on_status with the status name; swallow callback errors so init continues."""
    if not callable(on_status):
        return
    if status_code not in SdkStatusCodeEnum:
        return
    try:
        on_status(status_code.value)
    except Exception:
        pass
