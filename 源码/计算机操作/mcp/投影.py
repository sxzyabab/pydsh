'把一次工具执行投影成 MCP 调用结果：文本留下，截图变成内联图像'
from __future__ import annotations
lazy from base64 import b64encode as 编码base64
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
if 仅类型检查:
    from ...附件.附件 import 附件插件

__all__=['截图投递','投影工具结果']

class 截图投递:
    '一次投影使用的附件存储，以及这一张图该读哪一版'
    def __init__(自身,附件:附件插件,目标:可调用):
        '目标返回空时，投递存储里的规范化图像，而不是请求版本'
        自身.附件=附件
        自身.目标=目标

def 投影工具结果(结果:dict,推迟:list,投递:截图投递)->dict:
    '按发出顺序投影文本和图像。失败正文去掉渲染器前缀，因为 isError 已经标明失败'
    # 先收齐本次和推迟的块，失败消息用来剥掉渲染器前缀
    内容=[]
    失败消息=None
    if 结果['isError']:
        失败消息=结果['error']['message']
    块列表=list(结果['content'])
    for 消息 in 推迟:
        块列表.extend(消息['content'])
    # 文本去掉 Error:/错误: 前缀；图像按目标读请求版，没有目标就读存储版
    for 块 in 块列表:
        种类=块['type']
        if 种类=='text':
            文本=块['text']
            if 失败消息 is not None and (
                    文本=='Error: '+失败消息 or 文本=='错误: '+失败消息):
                文本=失败消息#渲染器前缀：上游是 Error:，本地工具错误是「错误: 」
            内容.append({'type':'text','text':文本})
        elif 种类=='image':
            图像=块['attachment']
            目标=投递.目标(图像)
            if 目标 is None:
                存储=投递.附件.读取图像(图像)
                数据=存储.数据
                媒体=存储.引用.媒体类型
            else:
                请求图=投递.附件.读取图像请求(图像,目标)
                数据=请求图.数据
                媒体=请求图.媒体类型
            内容.append({
                'type':'image',
                'data':编码base64(数据).decode('ascii'),
                'mimeType':媒体,
            })
        else:
            内容.append({'type':'text','text':'['+种类+' content omitted]'})
    if 结果['isError']:
        return {'content':内容,'isError':True}
    return {'content':内容}
