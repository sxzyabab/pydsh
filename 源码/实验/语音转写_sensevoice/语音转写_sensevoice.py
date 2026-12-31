from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import os
lazy from urllib.parse import urlparse
lazy from .配置 import sensevoice配置
lazy from .识别器 import sensevoice工作者
lazy from .输入 import 语言表
lazy from ..语音转写.类型 import 提供方信息,安装估算,语音提供方,语音准备
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ..语音转写.类型 import 语音输入,转写结果

__all__=['语音转写_sensevoice插件','sensevoice配置']

class 语音转写_sensevoice插件:
    '登记本地识别器；启用时只检查磁盘缓存'
    依赖=['speechToText','subprocess']
    Config=sensevoice配置

    def __init__(自身,上下文:上下文,配置值:sensevoice配置):
        '记下上下文与已校验配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        配置对象=自身.配置值.转字典()
        for 路径 in (配置对象['dataRoot'],配置对象['modelDirectory'],配置对象['vadModelPath']):
            if 路径 is not None and not os.path.isabs(路径):
                raise RuntimeError('SenseVoice 路径必须是绝对路径：'+路径)
        源表=配置对象['modelOrigins'] if 配置对象['modelOrigin'] is None else [配置对象['modelOrigin']]
        for 源 in 源表:
            urlparse(源)
        工作者=sensevoice工作者(上下文,配置对象)
        估算字节=1000000000 if 配置对象['precision']=='int8' else 2000000000
        def 挂()->可调用:
            '登记提供方'
            def 转写(输入:语音输入,信号:object)->转写结果:
                '交给工作者'
                return 工作者.transcribe(输入,信号)
            卸=上下文.speechToText.登记(语音提供方(
                提供方信息(
                    配置对象['providerId'],
                    'SenseVoiceSmall ('+配置对象['precision'].upper()+')',
                    'host-local',
                    tuple(语言表),
                    安装估算(估算字节,估算字节,1,10),
                    tuple(工作者.downloadSources),
                ),
                转写,
                语音准备(工作者.读快照,工作者.订,工作者.prepare,工作者.cancel),
            ))
            工作者.inspect()
            def 拆():
                '先停工作者，再卸注册并等已接收工作结清'
                工作者.dispose()
                卸()
            return 拆
        上下文.副作用(挂)

default=语音转写_sensevoice插件
