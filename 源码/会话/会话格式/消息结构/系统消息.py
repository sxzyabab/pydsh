'原生系统消息字段，在物理恢复丢弃该行之前检查'
from ..异常 import 会话格式错误
from ..json import 是否会话格式json对象,会话格式计数

__all__=['记录','字符串','正数','图像','断言v4系统消息字段']

def 记录(待验值,主语):
    '要求值为对象'
    if not 是否会话格式json对象(待验值):
        raise 会话格式错误('format v4 的 '+主语+' 必须是对象')
    return 待验值

def 字符串(待验值,主语,非空=False):
    '要求值为字符串，可选非空'
    if not isinstance(待验值,str) or (非空 and len(待验值)==0):
        raise 会话格式错误('format v4 的 '+主语+' 必须是字符串'+('且非空' if 非空 else ''))

def 正数(待验值,主语):
    '要求值为正计数'
    if 会话格式计数(待验值,主语)==0:#须为正
        raise 会话格式错误('format v4 的 '+主语+' 必须为正')

def 图像(待验值):
    '校验系统图像附件字段'
    附件=记录(待验值,'系统图像附件')
    字符串(附件.get('attachmentId'),'系统图像 attachmentId',True)
    if 附件.get('mediaType') not in ('image/png','image/jpeg','image/webp','image/gif'):
        raise 会话格式错误('format v4 系统图像需要受支持的 mediaType')
    会话格式计数(附件['bytes'],'系统图像字节')
    正数(附件.get('width'),'系统图像宽度')
    正数(附件.get('height'),'系统图像高度')
    if 'name' in 附件:
        字符串(附件['name'],'系统图像名称')
    if 'originalDimensions' in 附件:
        原始=记录(附件['originalDimensions'],'系统图像 originalDimensions')
        正数(原始.get('width'),'系统图像原始宽度')
        正数(原始.get('height'),'系统图像原始高度')

def 断言v4系统消息字段(行):
    '独立于历史消息表示校验系统字段，额外 JSON 字段予以保留'
    if not 是否会话格式json对象(行) or 行.get('type')!='system/message':
        return
    数据=记录(行.get('data'),'system/message 的 data')
    正数(数据.get('turn'),'system/message 的 turn')
    正数(数据.get('step'),'system/message 的 step')
    消息=记录(数据.get('message'),'系统消息')
    字符串(消息.get('id'),'系统消息 id',True)
    if 消息.get('role')!='system':
        raise 会话格式错误('format v4 系统消息需要 system 角色')
    内容=消息.get('content')
    if not isinstance(内容,list):
        raise 会话格式错误('format v4 系统消息需要内容数组')
    for 内容项 in 内容:
        内容块=记录(内容项,'系统内容块')
        字符串(内容块.get('type'),'系统内容 type',True)
        类型=内容块['type']
        if 类型=='text' or 类型=='reasoning':
            字符串(内容块.get('text'),'系统内容文本')
        elif 类型=='tool-call':
            字符串(内容块.get('id'),'系统 tool-call 的 id',True)
            字符串(内容块.get('name'),'系统 tool-call 的 name',True)
            字符串(内容块.get('arguments'),'系统 tool-call 的 arguments')
        elif 类型=='image':
            图像(内容块.get('attachment'))
        elif 类型=='tool-result':
            raise 会话格式错误('format v4 系统内容拒绝已退役的 tool-result 包装')
