'DeepSeek 云端语音合成的部署配置。providerId 是登记名，idleTimeoutMs 是等待下一块音频的上限，首块也计入'
from __future__ import annotations
from ...依赖.schemastery import 字符串字段,自然数字段,字典字段
from ...工具.超时 import 定时器延迟上限毫秒

__all__=['配置模式','解析选项']

配置模式=字典字段(字典结构={
    'providerId':字符串字段(最小长度=1,默认值='deepseek-tts'),
    'idleTimeoutMs':自然数字段(最小=1,最大=定时器延迟上限毫秒,默认值=30000),
})

def 解析选项(配置值:dict)->dict:
    '把已补过默认值的配置收成每次请求都要用的两份事实'
    return {'providerId':配置值['providerId'],'idleTimeoutMs':配置值['idleTimeoutMs']}
