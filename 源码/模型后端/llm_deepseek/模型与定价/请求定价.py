'DeepSeek 路由的提供方侧请求图定价'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy from ...llm import 附件引用工具
lazy from ....附件.附件 import 请求投影工具,图像请求目标
lazy from .图片令牌 import 深求图片令牌,深求请求图尺寸

__all__=[
    '默认最大请求文件字节','默认每请求最大图片数','默认低细节图像素预算',
    '默认请求图最大字节','请求图硬上限字节','请求图最大边','请求图定价器','深求图片请求定价',
]

默认最大请求文件字节=128*1024*1024
默认每请求最大图片数=600
默认低细节图像素预算=512*512
默认请求图最大字节=2*1024*1024#软目标；超过它的编码结果保留分辨率，只有超过硬上限才继续缩小
请求图硬上限字节=32*1024*1024#提供方对单张请求图的编码字节硬上限
请求图最大边=4096

@数据类(frozen=True)
class 图片价格条:
    '一张请求图的视觉 token 与占位或句柄文本。交给别的包时组回 visualTokens 与 text'
    视觉令牌:int
    文本:str

    def 成字典(自身)->dict:
        '交给 token 计量方的价格字典'
        return {'visualTokens':自身.视觉令牌,'text':自身.文本}

class 请求图定价器:
    '一条路由的按序图片定价。交出时组回 priceImages 回调'
    def __init__(自身,连接:dict,模型:str,解析访问:可调用|None):
        '记下连接快照、模型号与可选的图片访问解析'
        自身.连接=连接
        自身.模型=自身.找目录条目(模型)
        自身.解析访问=解析访问
        自身.有图=自身.模型 is not None and 'image' in (自身.模型['inputModalities'] if 'inputModalities' in 自身.模型 else ())

    @staticmethod
    def 解析最大字节(模型:dict)->int:
        '一条 DeepSeek 模型路由对每张请求图使用的软字节目标'
        return 模型['imageTargetBytes'] if 'imageTargetBytes' in 模型 and 模型['imageTargetBytes'] is not None else 默认请求图最大字节

    @classmethod
    def 解析目标(类,模型:dict,图源:dict)->图像请求目标:
        '一条路由为一张源图选择的确定性请求目标。小图不放大'
        预算=默认低细节图像素预算 if 模型.get('imagePixelBudget')=='low' else 模型.get('imagePixelBudget')
        if 预算 is None:
            投影=深求请求图尺寸(图源['width'],图源['height'])
        else:
            投影=请求投影工具.请求图像尺寸(图源['width'],图源['height'],预算)
        if max(投影.宽度,投影.高度)>请求图最大边:
            封顶=请求投影工具.长边尺寸(图源['width'],图源['height'],请求图最大边)
        else:
            封顶=投影
        return 图像请求目标(封顶.宽度,封顶.高度,请求图硬上限字节,类.解析最大字节(模型))

    def 找目录条目(自身,模型号:str)->dict|None:
        '按 id 找这一代连接里的目录条目'
        for 条目 in 自身.连接['models']:
            if 条目['id']==模型号:
                return 条目
        return None

    def 访问文案(自身,引用:dict)->dict|None:
        '图片访问解析缺席时交 None'
        return 自身.解析访问(引用) if 自身.解析访问 is not None else None

    def 仅文本价(自身,图片块:dict)->图片价格条:
        '纯文本路由用确定性文本替换一张图'
        return 图片价格条(0,附件引用工具.仅文本图片文案(图片块['attachment']))

    def 视觉价(自身,图片项:dict)->图片价格条:
        '保留图按投影尺寸计价，卸载图按占位文本'
        引用=图片项['attachment']
        if 图片项.get('offloaded') is True:
            return 图片价格条(0,附件引用工具.卸载图片文案(引用,自身.访问文案(引用)))
        目标=自身.解析目标(自身.模型,引用)
        return 图片价格条(深求图片令牌(目标.宽度,目标.高度),附件引用工具.请求图片句柄文案(引用,目标,自身.访问文案(引用)))

    def 定价(自身,图列表:list)->list:
        '按出现顺序给每张图定价'
        if not 自身.有图:
            return [自身.仅文本价(图片项).成字典() for 图片项 in 图列表]
        return [自身.视觉价(图片项).成字典() for 图片项 in 图列表]

def 深求图片请求定价(连接:dict,模型:str,解析访问:可调用|None=None)->dict:
    '从已校验连接快照构建一条 DeepSeek 路由的请求图定价'
    定价器=请求图定价器(连接,模型,解析访问)
    return {'priceImages':定价器.定价}
