'原生系统消息字段，在物理恢复丢弃该行之前检查'
from __future__ import annotations
from ..异常 import 会话格式错误
from ..json import (
    是否会话格式json对象,
    会话格式计数,
    要求对象,
    要求字符串,
    要求正计数,
)

__all__=['系统消息校验']

class 系统消息校验:
    'system/message 行上独立于历史消息表示的系统字段'

    @staticmethod
    def 断言图像(待验值:object):
        '校验系统图像附件字段'
        附件=要求对象(待验值,'系统图像附件')
        要求字符串(附件.get('attachmentId'),'系统图像 attachmentId',True)
        if 附件.get('mediaType') not in ('image/png','image/jpeg','image/webp','image/gif'):
            raise 会话格式错误('format v4 系统图像需要受支持的 mediaType')
        会话格式计数(附件['bytes'],'系统图像字节')
        要求正计数(附件.get('width'),'系统图像宽度')
        要求正计数(附件.get('height'),'系统图像高度')
        if 'name' in 附件:
            要求字符串(附件['name'],'系统图像名称')
        if 'originalDimensions' in 附件:
            原始=要求对象(附件['originalDimensions'],'系统图像 originalDimensions')
            要求正计数(原始.get('width'),'系统图像原始宽度')
            要求正计数(原始.get('height'),'系统图像原始高度')

    @staticmethod
    def 断言内容块(内容块:dict):
        '校验系统消息内容数组中一块的字段'
        要求字符串(内容块.get('type'),'系统内容 type',True)
        类型=内容块['type']
        if 类型=='text' or 类型=='reasoning':
            要求字符串(内容块.get('text'),'系统内容文本')
        elif 类型=='tool-call':
            要求字符串(内容块.get('id'),'系统 tool-call 的 id',True)
            要求字符串(内容块.get('name'),'系统 tool-call 的 name',True)
            要求字符串(内容块.get('arguments'),'系统 tool-call 的 arguments')
        elif 类型=='image':
            系统消息校验.断言图像(内容块.get('attachment'))
        elif 类型=='tool-result':
            raise 会话格式错误('format v4 系统内容拒绝已退役的 tool-result 包装')

    @staticmethod
    def 断言(行:object):
        '独立于历史消息表示校验系统字段，额外 JSON 字段予以保留'
        if not 是否会话格式json对象(行) or 行.get('type')!='system/message':
            return
        数据=要求对象(行.get('data'),'system/message 的 data')
        要求正计数(数据.get('turn'),'system/message 的 turn')
        要求正计数(数据.get('step'),'system/message 的 step')
        消息=要求对象(数据.get('message'),'系统消息')
        要求字符串(消息.get('id'),'系统消息 id',True)
        if 消息.get('role')!='system':
            raise 会话格式错误('format v4 系统消息需要 system 角色')
        内容=消息.get('content')
        if not isinstance(内容,list):
            raise 会话格式错误('format v4 系统消息需要内容数组')
        for 内容项 in 内容:
            系统消息校验.断言内容块(要求对象(内容项,'系统内容块'))

