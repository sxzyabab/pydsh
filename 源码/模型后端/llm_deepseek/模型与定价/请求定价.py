'DeepSeek 路由的提供方侧请求图定价'
from dataclasses import dataclass as 数据类
from ...llm import 卸载图片文案,请求图片句柄文案,仅文本图片文案
from ....附件.附件 import 长边尺寸,请求图像尺寸,图像请求目标
from .图片令牌 import 深求图片令牌,深求请求图尺寸

@数据类(frozen=True)
class 图片价格条:
    '一张请求图的视觉 token 与占位或句柄文本。交给别的包时组回 visualTokens 与 text'
    视觉令牌:int
    文本:str

@数据类(frozen=True)
class 图片定价器:
    '一条路由的按序图片定价。交给别的包时组回 priceImages'
    定价图片:object

__all__=[
    '默认最大请求文件字节','默认每请求最大图片数','默认低细节图像素预算',
    '默认请求图最大字节','请求图最大边','解析请求图最大字节','解析请求图目标','深求图片请求定价',
]

默认最大请求文件字节=128*1024*1024
默认每请求最大图片数=600
默认低细节图像素预算=512*512
默认请求图最大字节=2*1024*1024
请求图最大边=4096

def 解析请求图最大字节(模型):
    '一条 DeepSeek 模型路由对每张请求图使用的编码字节目标'
    return 模型['imageMaxBytes'] if 'imageMaxBytes' in 模型 and 模型['imageMaxBytes'] is not None else 默认请求图最大字节

def 解析请求图目标(模型,图源):
    '一条路由为一张源图选择的确定性请求目标。小图不放大'
    预算=默认低细节图像素预算 if 模型.get('imagePixelBudget')=='low' else 模型.get('imagePixelBudget')
    if 预算 is None:
        投影=深求请求图尺寸(图源['width'],图源['height'])
    else:
        投影=请求图像尺寸(图源['width'],图源['height'],预算)
    if max(投影.宽度,投影.高度)>请求图最大边:
        封顶=长边尺寸(图源['width'],图源['height'],请求图最大边)
    else:
        封顶=投影
    return 图像请求目标(封顶.宽度,封顶.高度,解析请求图最大字节(模型))

def 仅文本价(图片块):
    '纯文本路由用确定性文本替换一张图'
    价格=图片价格条(0,仅文本图片文案(图片块['attachment']))
    return {'visualTokens':价格.视觉令牌,'text':价格.文本}

def 深求图片请求定价(连接,模型,解析访问=None):
    '从已校验连接快照构建一条 DeepSeek 路由的请求图定价'
    目录模型=None
    for 条目 in 连接['models']:
        if 条目['id']==模型:
            目录模型=条目
            break
    模态=目录模型['inputModalities'] if 目录模型 is not None and 'inputModalities' in 目录模型 else None
    if 模态 is None or 'image' not in 模态:
        def 定价纯文本(图列表):
            '每张都按纯文本替换'
            return [仅文本价(图片项) for 图片项 in 图列表]
        定价器=图片定价器(定价纯文本)
        return {'priceImages':定价器.定价图片}
    def 定价视觉(图列表):
        '保留图按投影尺寸计价，卸载图按占位文本'
        结果=[]
        for 图片项 in 图列表:
            引用=图片项['attachment']
            if 图片项.get('offloaded') is True:
                访问=解析访问(引用) if 解析访问 is not None else None
                价格=图片价格条(0,卸载图片文案(引用,访问))
                结果.append({'visualTokens':价格.视觉令牌,'text':价格.文本})
                continue
            目标=解析请求图目标(目录模型,引用)
            访问=解析访问(引用) if 解析访问 is not None else None
            价格=图片价格条(深求图片令牌(目标.宽度,目标.高度),请求图片句柄文案(引用,目标,访问))
            结果.append({'visualTokens':价格.视觉令牌,'text':价格.文本})
        return 结果
    定价器=图片定价器(定价视觉)
    return {'priceImages':定价器.定价图片}
