'确定性 Messages 图片准备：Files 引用与有界内联回退'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ...llm import 语言模型错误,需要卸载图片
lazy from ...llm import 内容投影工具,附件引用工具
lazy from .请求定价 import 请求图定价器
lazy from ..文件与上传.请求文件 import 图片位置
if 仅类型检查:
    from ....附件.附件 import 附件插件
    from ..文件与上传.请求文件 import 请求文件

__all__=['图片预算','图片准备工具']

@数据类(frozen=True)
class 图片预算:
    '一种表示下的卸载边界。交给内容投影时组回 representation 等原键'
    表示:str
    最大字节:int
    最大张数:int
    字节量子:int
    张数量子:int

    def 成政策(自身)->dict:
        '交给共享内容投影的预算字典'
        return {
            'representation':自身.表示,
            'maxBytes':自身.最大字节,
            'maxImages':自身.最大张数,
            'byteQuantum':自身.字节量子,
            'countQuantum':自身.张数量子,
        }

    @classmethod
    def 按表示(类,连接:dict,表示:str)->图片预算:
        '按表示形态取卸载边界'
        return 类(
            表示,
            连接['maxRequestFilesBytes'] if 表示=='raw' else 连接['maxInlineRequestImageBytes'],
            连接['maxImagesPerRequest'],
            连接['imageOffloadByteQuantum'] if 表示=='raw' else 连接['inlineImageOffloadByteQuantum'],
            连接['imageOffloadCountQuantum'],
        )

class 图片准备工具:
    '一次请求的保留图解析与内联预算检查'
    @staticmethod
    def 引用(块列表:list):
        '产出图片块上的附件引用'
        for 内容块 in 块列表:
            if 内容块.get('type')=='image':
                yield 内容块['attachment']

    @staticmethod
    def 找目录条目(连接:dict,模型号:str)->dict|None:
        '按 id 找这一代连接里的目录条目'
        for 条目 in 连接['models']:
            if 条目['id']==模型号:
                return 条目
        return None

    @staticmethod
    def 断言可放(消息列表:list,版本:dict,连接:dict,表示:str):
        '按表示字节再计需卸载张数'
        def 字节(内容块:dict)->int:
            '该出现的表示字节'
            return 版本[内容块['attachment']['attachmentId']].字节数
        卸载张=内容投影工具.必需图片卸载(消息列表,图片预算.按表示(连接,表示).成政策(),字节)
        if 卸载张>0:
            raise 需要卸载图片(
                'DeepSeek 消息的 '+表示+' 请求图片超出路由预算；还必须卸载最旧的 '+str(卸载张)+' 次出现。',
                {'offloadImages':卸载张},
            )

    @classmethod
    def 准备(类,历史:list,连接:dict,模型号:str,附件仓:附件插件|None,访问:可调用|None)->tuple:
        '在转成 Messages 内容前归一保留的图片引用'
        版本={}

        def 卸载文案(引用:dict)->str:
            '卸载占位'
            return 附件引用工具.卸载图片文案(引用,访问(引用) if 访问 is not None else None)
        消息列表=内容投影工具.投影卸载图片(历史,卸载文案)
        if not any(内容投影工具.内容含图片(消息.get('content') or []) for 消息 in 消息列表):
            return 消息列表,版本
        模型=类.找目录条目(连接,模型号)
        模态=模型['inputModalities'] if 模型 is not None and 'inputModalities' in 模型 else None
        if 模态 is None or 'image' not in 模态 or 附件仓 is None:
            raise 语言模型错误('DeepSeek 消息的图片输入需要视觉模型与附件服务','UNSUPPORTED_CONTENT')
        for 消息 in 消息列表:
            角色=消息.get('role')
            if 角色!='user' and 角色!='tool' and 内容投影工具.内容含图片(消息.get('content') or []):
                raise 语言模型错误('DeepSeek 消息只在用户消息和工具结果中支持图片','UNSUPPORTED_CONTENT')
        for 消息 in 消息列表:
            for 引用 in 类.引用(消息.get('content') or []):
                标识=引用['attachmentId']
                if 标识 not in 版本:
                    版本[标识]=附件仓.读取图像请求(引用,请求图定价器.解析目标(模型,引用))
        类.断言可放(消息列表,版本,连接,'raw')
        return 消息列表,版本

    @classmethod
    def 内联(类,消息列表:list,版本:dict,连接:dict)->list:
        '内联预算内要求已记录卸载'
        类.断言可放(消息列表,版本,连接,'base64')
        return 消息列表

    @classmethod
    def 解析文件标识(类,消息列表:list,版本:dict,文件:请求文件)->dict:
        '把保留图解析成 Files id'
        标识表={}
        消息下标=0
        for 消息 in 消息列表:
            图号=0
            for 引用 in 类.引用(消息.get('content') or []):
                图号+=1
                版本项=版本[引用['attachmentId']]
                标识表[引用['attachmentId']]=文件.解析(版本项,图片位置(消息下标+1,图号))
            消息下标+=1
        return 标识表
