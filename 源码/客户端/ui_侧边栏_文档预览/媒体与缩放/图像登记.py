'图片元数据和正文'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
from ..服务.标签寿命 import 保留文档标签
from .存储 import 缩放存储
from .图像体 import 图像体
if 仅类型检查:
    from ....依赖.cordis import 上下文

__all__=['图像体','图像体标识','图像扩展','二进制图像扩展','登记']

图像体标识='@deepseek-ai/dsh-client-ui-sidebar-documentpreview/image'
图像扩展=('png','jpg','jpeg','gif','webp','bmp','ico','svg')
二进制图像扩展=('png','jpg','jpeg','gif','webp','bmp','ico')

def 登记(上下文:上下文,配置:object=None):
    '登记图片元数据和正文。SVG 不进二进制名单，源文本仍值得读'
    def 标题()->str:
        '实现名。是图片'
        return '图片'
    def 登记元数据()->object:
        '登记图片后缀'
        return 上下文.documentPreviews.登记({
            'id':图像体标识,
            'extensions':图像扩展,
            'binaryExtensions':二进制图像扩展,
            'priority':'builtin',
            'title':标题,
            'loading':'bytes-complete',
            'wrap':False,
        })
    上下文.副作用(登记元数据,'document-image: metadata')
    缩放表={}
    def 取(会话标识:object)->缩放存储:
        '这一会话的缩放偏好，第一次用时才建'
        if 会话标识 not in 缩放表:
            缩放表[会话标识]=缩放存储(上下文)
        return 缩放表[会话标识]
    def 忘掉(会话标识:object):
        '丢掉这一会话的缩放偏好'
        缩放表.pop(会话标识,None)
    def 会话拆除(派发对象:object,会话:object):
        忘掉(会话.id)
    上下文.监听('session/disposed',会话拆除)
    拿住=保留文档标签(上下文)
    def 登记正文()->object:
        '挂上图片正文，并按标签寿命忘掉缩放'
        def 登记()->object:
            '登记图像体'
            def 注入(会话标识:object,*位置参数:object)->dict:
                '标签结束时忘掉缩放'
                实例=取(会话标识)
                def 保留(标签标识:object):
                    拿住(标签标识,实例.遗忘)
                return {
                    '存储':实例,
                    'retainTab':保留,
                }
            return 上下文.slots.register({
                'name':'sidebar.right.tab.document',
                'key':图像体标识,
                'inject':注入,
            },图像体)
        return 上下文.slots.inject('sidebar.right.tab.document',登记)
    上下文.副作用(登记正文,'document-image: body')
