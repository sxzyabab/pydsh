'sensevoice 本地语音转写的部署配置。模型与 VAD 的路径、精度、来源与各阶段时限'
from __future__ import annotations
from typing import Literal
from pydantic import BaseModel,ConfigDict,Field,field_validator
from ...工具.超时 import 定时器延迟上限毫秒

__all__=['sensevoice配置','应用配置','缺省源']

源模式=r'^https?://[^/\s?#@]+/?$'
缺省源=('https://huggingface.co','https://hf-mirror.com')


class sensevoice配置(BaseModel):
    'sensevoice 提供方的配置。缺席的键取默认值，未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    提供方名:str=Field('sensevoice-local',alias='providerId',min_length=1,description='登记到 speechToText 的提供方名')
    数据根:str=Field(alias='dataRoot',min_length=1,description='模型与临时数据的根目录')
    模型目录:str|None=Field(None,alias='modelDirectory',min_length=1,description='现成的模型目录，省略则下载到数据根')
    vad模型路径:str|None=Field(None,alias='vadModelPath',min_length=1,description='现成的 VAD 模型路径')
    精度:Literal['int8','fp32']=Field('int8',alias='precision',description='模型精度')
    模型来源:str|None=Field(None,alias='modelOrigin',pattern=源模式,description='单个下载源，覆盖来源表')
    模型来源表:tuple[str,...]=Field(缺省源,alias='modelOrigins',min_length=1,description='按序尝试的下载源')
    探测超时毫秒:int=Field(3000,alias='modelProbeTimeoutMs',ge=1,le=定时器延迟上限毫秒,description='探测下载源可用的超时')
    线程数:int=Field(2,alias='threads',ge=1,description='推理线程数')
    分段秒:float=Field(30,alias='segmentSeconds',ge=1,le=120,description='一段音频的最长秒数')
    vad阈值:float=Field(0.5,alias='vadThreshold',ge=0,le=1,description='语音活动检测阈值')
    最短语音秒:float=Field(0.25,alias='minSpeechSeconds',ge=0,description='算作一段语音的最短时长')
    最短静音秒:float=Field(0.5,alias='minSilenceSeconds',ge=0.01,description='切断一段语音的最短静音')
    音频字节上限:int=Field(4*1024*1024,alias='maxAudioBytes',ge=46,description='一次上传的音频字节上限')
    准备超时毫秒:int=Field(3600000,alias='prepareTimeoutMs',ge=1,le=定时器延迟上限毫秒,description='下载并准备模型的截止')
    推理超时毫秒:int=Field(120000,alias='inferenceTimeoutMs',ge=1,le=定时器延迟上限毫秒,description='一次转写的截止')
    空闲超时毫秒:int=Field(300000,alias='idleTimeoutMs',ge=0,le=定时器延迟上限毫秒,description='空闲多久后回收子进程，0 表示不回收')
    最大待处理:int=Field(4,alias='maxPending',ge=1,description='同时最多排几次转写')
    宽限毫秒:int=Field(1000,alias='graceMs',ge=1,le=定时器延迟上限毫秒,description='终止子进程的宽限')
    日志字节上限:int=Field(64*1024,alias='maxLogBytes',ge=1,description='子进程日志的收集上限')
    响应字节上限:int=Field(128*1024,alias='maxResponseBytes',ge=1,description='一次识别结果的正文上限')
    进度间隔毫秒:int=Field(100,alias='progressIntervalMs',ge=1,le=定时器延迟上限毫秒,description='进度通知的最小间隔')

    @field_validator('模型来源表')
    @classmethod
    def 核对来源表(类,待验:tuple)->tuple:
        '每一项都要能当下载源的根'
        import re
        for 一项 in 待验:
            if re.match(源模式,一项) is None:
                raise ValueError('modelOrigins 的每一项都必须是 http(s) 地址的根')
        return 待验

    def 转字典(自身)->dict:
        '收成运行期与子进程入口认的线上字典'
        return 自身.model_dump(by_alias=True)


def 应用配置(原始:object)->dict:
    '子进程入口从命令行 JSON 读配置：先按模式补默认，再交回线上字典'
    return sensevoice配置.model_validate({} if 原始 is None else 原始).转字典()
