'DeepSeek 云端语音合成的部署配置。providerId 是登记名，idleTimeoutMs 是等待下一块音频的上限，首块也计入'
from __future__ import annotations
lazy from pydantic import BaseModel,ConfigDict,Field
lazy from ...工具.超时 import 定时器延迟上限毫秒

__all__=['合成配置']


class 合成配置(BaseModel):
    'DeepSeek 语音合成的配置。缺席的键取默认值，未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    提供方名:str=Field('deepseek-tts',alias='providerId',min_length=1,description='登记到 textToSpeech 的提供方名')
    空闲超时毫秒:int=Field(30000,alias='idleTimeoutMs',ge=1,le=定时器延迟上限毫秒,description='等待下一块音频的上限，首块也计入')

    def 转选项(自身)->dict:
        '收成每次请求都要用的线上字典'
        return 自身.model_dump(by_alias=True)
