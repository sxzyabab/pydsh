'带认证的语音能力入口。界面直接读这个服务'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
import math
from ...基础设施.通用工具 import 严格解码base64
from ...依赖.cordis import 服务
from ...依赖.schemastery import 自然数字段,数字字段,字典字段
from ..语音转写 import 校验波形
from ..语音转写 import 语音请求
from .异常 import 语音转写错误
from .类型 import 录音上限,语音目录,控制器转写请求,选择补丁
from . import 类型,异常
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['配置','语音转写插件','语音目录','控制器转写请求']

配置=字典字段(字典结构={
    'maxAudioBytes':自然数字段(最小=46,默认值=4*1024*1024),
    'maxDurationSeconds':数字字段(最小=1,默认值=120),
})

def 获取配置(配置值:dict|None,字段名:str,缺省:int)->int|float:
    '配置映射缺席用缺省'
    if 配置值 is None or 字段名 not in 配置值:
        return 缺省
    return 配置值[字段名]

class 语音转写插件(服务):
    '带认证的语音能力入口'
    依赖=['speechToText']
    Config=配置

    def __init__(自身,上下文:上下文,配置值:dict|None=None):
        '登记 speechController'
        super().__init__(上下文,'speechController')
        自身.上下文=上下文
        自身.最大音频字节=获取配置(配置值,'maxAudioBytes',4*1024*1024)
        自身.最大时长秒=获取配置(配置值,'maxDurationSeconds',120)

    def 限制(自身)->录音上限:
        '录音接收上限'
        return 录音上限(自身.最大音频字节,自身.最大时长秒)

    def 列出目录(自身)->语音目录:
        '读提供方选择，不准备识别器'
        快照=自身.上下文.speechToText.获取快照()
        上限=自身.限制()
        return 语音目录(快照.提供方,快照.选择,上限.最大音频字节,上限.最大时长秒)

    def 跟随(自身):
        '独立于会话的就绪流'
        for 快照 in 自身.上下文.speechToText.跟随():
            上限=自身.限制()
            yield 语音目录(快照.提供方,快照.选择,上限.最大音频字节,上限.最大时长秒)

    def 配置选择(自身,补丁:选择补丁):
        '持久化识别偏好'
        return 自身.上下文.speechToText.配置选择(补丁)

    def 准备(自身,提供方标识:str,选项:dict|None=None):
        '启动或加入宿主准备任务'
        自身.上下文.speechToText.准备(提供方标识,选项)

    def 取消准备(自身,提供方标识:str):
        '显式取消准备'
        return 自身.上下文.speechToText.取消准备(提供方标识)

    def 转写(自身,请求:控制器转写请求)->object:
        '校验规范 base64 WAV 后走指定提供方'
        编码=请求.音频基64
        上限=math.ceil(自身.最大音频字节/3)*4
        if len(编码)>上限:
            raise 语音转写错误('音频无效或超过配置的字节上限 (speech/invalid-audio: encoding-or-size)')
        def 转换失败(错误:Exception):
            '本包错误原样抛出；其余包成转写失败'
            if isinstance(错误,语音转写错误):
                raise 错误
            raise 语音转写错误(f'{错误} (speech/transcription-failed)')
        try:
            音频=严格解码base64(编码)
            if len(音频)>自身.最大音频字节:
                raise RuntimeError('音频超过了配置的字节上限')
            校验波形(音频,自身.最大时长秒)
            规格=自身.上下文.speechToText.解析(语音请求(音频,请求.提供方标识,请求.语言))
            return 自身.上下文.speechToText.转写(规格)
        except Exception as 错误:
            转换失败(错误)

default=语音转写插件
