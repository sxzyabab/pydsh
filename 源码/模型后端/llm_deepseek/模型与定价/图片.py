'确定性 Messages 图片准备：Files 引用与有界内联回退'
from dataclasses import dataclass as 数据类
from ...llm import 语言模型错误 as 大模型错误,需要卸载图片
from ...llm import 内容含图片,卸载图片文案,投影卸载图片,必需图片卸载
from .请求定价 import 深求图片请求定价,解析请求图目标
from ..文件与上传.请求文件 import 图片位置

@数据类(frozen=True)
class 图片预算:
    '一种表示下的卸载边界。交给内容投影时组回 representation 等原键'
    表示:str
    最大字节:int
    最大张数:int
    字节量子:int
    张数量子:int

__all__=['图片定价','准备图片','内联图片','准备文件标识']

图片定价=深求图片请求定价

def 边界(连接,表示):
    '按表示形态取卸载边界'
    return 图片预算(
        表示,
        连接['maxRequestFilesBytes'] if 表示=='raw' else 连接['maxInlineRequestImageBytes'],
        连接['maxImagesPerRequest'],
        连接['imageOffloadByteQuantum'] if 表示=='raw' else 连接['inlineImageOffloadByteQuantum'],
        连接['imageOffloadCountQuantum'],
    )

def 图片引用(块列表):
    '产出图片块上的附件引用'
    for 内容块 in 块列表:
        if 内容块.get('type')=='image':
            yield 内容块['attachment']

def 准备图片(历史,连接,模型号,附件仓,访问):
    '在转成 Messages 内容前归一保留的图片引用'
    版本={}
    def 卸载文案(引用):
        '卸载占位'
        return 卸载图片文案(引用,访问(引用) if 访问 is not None else None)
    消息列表=投影卸载图片(历史,卸载文案)
    if not any(内容含图片(消息.get('content') or []) for 消息 in 消息列表):
        return 消息列表,版本
    模型=None
    for 条目 in 连接['models']:
        if 条目['id']==模型号:
            模型=条目
            break
    模态=模型['inputModalities'] if 模型 is not None and 'inputModalities' in 模型 else None
    if 模态 is None or 'image' not in 模态 or 附件仓 is None:
        raise 大模型错误('DeepSeek 消息的图片输入需要视觉模型与附件服务','UNSUPPORTED_CONTENT')
    for 消息 in 消息列表:
        角色=消息.get('role')
        if 角色!='user' and 角色!='tool' and 内容含图片(消息.get('content') or []):
            raise 大模型错误('DeepSeek 消息只在用户消息和工具结果中支持图片','UNSUPPORTED_CONTENT')
    for 消息 in 消息列表:
        for 引用 in 图片引用(消息.get('content') or []):
            标识=引用['attachmentId']
            if 标识 not in 版本:
                版本[标识]=附件仓.读取图像请求(引用,解析请求图目标(模型,引用))
    断言图片可放(消息列表,版本,连接,'raw')
    return 消息列表,版本

def 内联图片(消息列表,版本,连接):
    '内联预算内要求已记录卸载'
    断言图片可放(消息列表,版本,连接,'base64')
    return 消息列表

def 断言图片可放(消息列表,版本,连接,表示):
    '按表示字节再计需卸载张数'
    def 字节(内容块):
        '该出现的表示字节'
        return 版本[内容块['attachment']['attachmentId']].字节数
    预算=边界(连接,表示)
    卸载张=必需图片卸载(消息列表,{
        'representation':预算.表示,
        'maxBytes':预算.最大字节,
        'maxImages':预算.最大张数,
        'byteQuantum':预算.字节量子,
        'countQuantum':预算.张数量子,
    },字节)
    if 卸载张>0:
        raise 需要卸载图片(
            'DeepSeek 消息的 '+表示+' 请求图片超出路由预算；还必须卸载最旧的 '+str(卸载张)+' 次出现。',
            {'offloadImages':卸载张},
        )

def 准备文件标识(消息列表,版本,文件):
    '把保留图解析成 Files id'
    标识表={}
    消息下标=0
    for 消息 in 消息列表:
        图号=0
        for 引用 in 图片引用(消息.get('content') or []):
            图号+=1
            版本项=版本[引用['attachmentId']]
            标识表[引用['attachmentId']]=文件.解析(版本项,图片位置(消息下标+1,图号))
        消息下标+=1
    return 标识表
