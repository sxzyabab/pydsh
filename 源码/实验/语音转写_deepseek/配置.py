'DeepSeek 云端语音转写的部署配置。providerId 是登记名，其余四项是一次请求的上限'
from __future__ import annotations
from ...依赖.schemastery import 字符串字段,自然数字段,数字字段,字典字段
from ...工具.超时 import 定时器延迟上限毫秒

__all__=['配置模式','解析选项']

配置模式=字典字段(字典结构={
    'providerId':字符串字段(最小长度=1,默认值='deepseek-asr'),
    'timeoutMs':自然数字段(最小=1,最大=定时器延迟上限毫秒,默认值=30000),#含读完响应正文的整次请求期限
    'maxRequestBytes':自然数字段(最小=1,默认值=8*1024*1024),#服务端拒收超过 8 MiB 的文件
    'maxDurationSeconds':数字字段(最小=1,默认值=120),#服务端拒收超过 120 秒的录音
    'maxResponseBytes':自然数字段(最小=1,默认值=64*1024),#一次识别结果的正文上限
})

def 解析选项(配置值:dict)->dict:
    '把已补过默认值的配置收成每次请求都要用的事实'
    return {
        'providerId':配置值['providerId'],
        'timeoutMs':配置值['timeoutMs'],
        'maxRequestBytes':配置值['maxRequestBytes'],
        'maxDurationSeconds':配置值['maxDurationSeconds'],
        'maxResponseBytes':配置值['maxResponseBytes'],
    }
