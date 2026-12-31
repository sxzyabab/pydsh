'DeepSeek 云端语音转写的部署配置。providerId 是登记名，其余四项是一次请求的上限'
from __future__ import annotations
lazy from pydantic import BaseModel,ConfigDict,Field
lazy from ...工具.超时 import 定时器延迟上限毫秒

__all__=['转写配置']


class 转写配置(BaseModel):
    'DeepSeek 语音转写的配置。缺席的键取默认值，未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    提供方名:str=Field('deepseek-asr',alias='providerId',min_length=1,description='登记到 speechToText 的提供方名')
    超时毫秒:int=Field(30000,alias='timeoutMs',ge=1,le=定时器延迟上限毫秒,description='含读完响应正文的整次请求期限')
    请求字节上限:int=Field(8*1024*1024,alias='maxRequestBytes',ge=1,description='上传文件的字节上限')
    时长秒上限:float=Field(120,alias='maxDurationSeconds',gt=0,description='录音的秒数上限')
    响应字节上限:int=Field(64*1024,alias='maxResponseBytes',ge=1,description='一次识别结果的正文上限')

    def 转选项(自身)->dict:
        '收成每次请求都要用的线上字典'
        return 自身.model_dump(by_alias=True)
